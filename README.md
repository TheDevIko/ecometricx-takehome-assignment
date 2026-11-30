# Meter-Data Ingestion Service

Downloads 15-minute electricity reads from a (mock) utility API, checks them, stores them in Postgres, joins hourly weather, and serves usage and run-completeness endpoints. Optionally writes an LLM-generated ingestion report per run.

## How to run

**1. Load the mock utility API image (once).** The image is provided as a file separate from the repo, one for amd64 and one for arm64 (Apple Silicon). Load the one that matches your machine:

```bash
docker load -i mock-utility-api-1.0-amd64.tar.gz
docker image ls ecmx/mock-utility-api     # should show the tag 1.0
```

**2. Set environment variables.** Create a `.env` file next to `docker-compose.yml` (it is git-ignored). Docker Compose reads it automatically and passes the values to the app container:

```bash
LLM_API_KEY=your-groq-api-key
```

| Variable | Required | Purpose |
|---|---|---|
| `LLM_API_KEY` | Only for `--report` | Groq API key, used to write the report summary. Get a free key at https://console.groq.com/keys. Without it, the service still runs and the report is written with a placeholder summary. |
| `LLM_BASE_URL` | No | OpenAI-compatible endpoint. Default: `https://api.groq.com/openai/v1` |
| `REPORT_MODEL` | No | Model for the summary. Default: `openai/gpt-oss-20b` |
| `REPORTS_DIR` | No | Location to store ingestion reports. Default: `reports` |

**3. Start everything:**

```bash
docker compose up --build
```

This starts Postgres, the mock utility API and the app (FastAPI on http://localhost:8000, interactive docs at `/docs`).

On a fresh database, Postgres creates the schema automatically: `docker-compose.yml` mounts `app/schemas/fin-schema.sql` into `/docker-entrypoint-initdb.d/01-schema.sql`. This only runs when the data volume is empty. After changing the schema file, recreate it:

```bash
docker compose down -v && docker compose up --build
```

Ingest one California date (data exists for 2026-10-28 to 2026-11-04):

```bash
docker compose run --rm app python -m ingest --date 2026-11-01
docker compose run --rm app python -m ingest --date 2026-11-01 --refetch   # re-download everyone
docker compose run --rm app python -m ingest --date 2026-11-01 --report    # also write the LLM report & needs groq_api_key 
```

| Flag | Meaning |
|---|---|
| `--date YYYY-MM-DD` | California date to ingest (required) |
| `--refetch` | Download every customer again, even those already `completed` (this is how corrected reads are picked up) |
| `--report` | Generate the ingestion report for the run (see below) |

Endpoints:

```
GET /customers/{id}/usage?from=YYYY-MM-DD&to=YYYY-MM-DD&granularity=hour|day
GET /runs/{date}
```

### Configuration

| Variable | Purpose | Default |
|---|---|---|
| `LLM_API_KEY` | Groq API key, only needed for `--report` | empty (report is written with a placeholder summary) |
| `LLM_BASE_URL` | OpenAI-compatible endpoint | `https://api.groq.com/openai/v1` |
| `REPORT_MODEL` | Model used for the summary | `openai/gpt-oss-20b` |

Put the key in a `.env` file next to `docker-compose.yml` (it is git-ignored); compose passes it to the app as `LLM_API_KEY`. The `./reports` folder is mounted into the app container, so report files appear on the host.

## How to run the tests

```bash
docker compose up -d db
docker compose run --rm app pytest -v
```

`tests/test_retry.py` and `tests/test_report.py` need no database or network. The other tests need Postgres and **truncate the tables** (`clean_db` fixture), so they wipe ingested data in the database they point at.

Tests cover: retry logic, idempotent storage, resuming a stopped run (including retrying failed customers and `--refetch`), the API endpoints, and the report (numbers table is always written, even when the LLM call fails or no key is set). The LLM is never called in tests.

## Design

**Flow of one run** (`IngestionService.run`): upsert customers, then for each customer fetch reads, dedupe, check, store; then fetch weather for each unique coordinate (5 in the mock data); then, with `--report`, write the report.

**Tables**

- `ingestion_runs`: one row per date (`ingestion_date` is `UNIQUE`). Reruns and `--refetch` reuse and update that row; there is no attempt history.
- `meter_reads_ingestion_status`: one row per customer per run (`completed` or `failed`), with `reads_ingested`, `missing_intervals`, `negative_reads` and a short `error_message`. This drives resuming, `GET /runs/{date}` and the report.
- `meter_reads`, `weather_reads`, `customers`: data tables, all written with upserts.

**Reliability**

- Rate limit: client-side limiter at 10 requests/second.
- Every request has a timeout; 429, 503 and timeouts are retried with exponential backoff, honoring `Retry-After`. Other 4xx (e.g. 404) are not retried.
- A customer's reads and its `completed` status row are written in **one transaction**, so a kill never leaves a customer marked done without its data.
- Customers that fail after all retries get a `failed` row with a short summarized error (for example "HTTP 429 from utility API"; the full traceback goes to the logs) and the loop continues. The run itself is marked `failed` only for run-level errors (customers fetch, weather, unexpected bugs).

**Resuming:** rerunning the same date skips customers already `completed` and downloads only the rest. `failed` customers are retried on the next run (not within the same run). A killed run leaves the run row as `running`.

## Choices the brief left open

**Corrected reads.** Only the latest revision per `(meter_id, interval_start)` is kept: the upsert overwrites only when the incoming `revision` is higher. Corrections only arrive when a date is fetched again, so use `--refetch`. Duplicates inside one response are collapsed (highest revision wins) before insert.

**Time handling.** Everything is stored in UTC. Expected intervals per day are computed from the California local-day boundaries converted to UTC, so 2026-11-01 (clocks go back) expects 100 intervals, not 96. Conversion to California time happens only when building API responses.

**Data checks.** Gaps: `missing_intervals = expected - distinct reads received`, stored per customer. Negative values are counted in `negative_reads` and stored as received (flagged, not dropped). Spike detection and a data-quality table are not implemented.

**Missing intervals and failed customers.** `intervals_missing` sums only `completed` customers, so it counts gaps in data that was downloaded. A failed customer has no data to measure, so it appears only in the failed count. Failed rows store 0 for `missing_intervals`.

**Weather API: Open-Meteo** (historical/archive API, via the official Python SDK). Chosen because it needs no API key, returns hourly data per latitude/longitude, and returns Unix timestamps (always UTC), which match the stored reads directly.

The request uses `timezone=America/Los_Angeles` with `start_date = end_date = <ingest date>`, so one call returns exactly one California day (24 hourly rows, 25 on 2026-11-01). The response timestamps are Unix seconds, which are always UTC, so they are converted to UTC datetimes and stored as `timestamptz` with no further conversion. Weather and meter reads are therefore both UTC and join by direct comparison.

**Weather matching.** Weather is hourly and meter reads are 15-minute, so each read gets the weather of the hour it falls in (the 14:00 to 14:45 reads all use the 14:00 weather). Coordinates are stored as requested (not Open-Meteo's snapped grid) as `numeric(9,6)`, so the join to `customers` is an exact match. In the usage endpoint, daily weather is the average of the hourly values (precipitation is the sum).

**Missing weather on the DST day.** On 2026-11-01 the California day has 25 hours, but the weather API returns only 24 hourly rows for that date when the request is made in local time, so one hour (the last one, `2026-11-02 07:00Z`) has no weather row. The weather is not invented or copied from a neighboring hour. The join to weather is a `LEFT JOIN`, so the reads for that hour are still returned, and the usage endpoint returns `"weather": null` for any period with no matching weather row. For daily rows, the average and sum are taken over the hours that do have weather.

A period with no weather therefore means "no weather data", not zero: precipitation or temperature is never defaulted to `0`.

**Usage endpoint format.**

- `from` and `to` are dates (`YYYY-MM-DD`) in California local time. **`to` is inclusive**: `from=2026-11-01&to=2026-11-04` returns Nov 1 to Nov 4 (4 daily rows).
- `granularity=hour` buckets by UTC hour, so the repeated 1:00 AM on 2026-11-01 appears as two rows (`-07:00` and `-08:00`); 2026-11-01 returns 25 hourly rows. `granularity=day` buckets by California calendar day.
- Hourly `period` is an ISO timestamp with offset; daily `period` is a plain date.
- Unknown customer: 404. No reads in range: 200 with `"data": []`. Period with no weather: `"weather": null`.

**Run endpoint.** `GET /runs/{date}` returns the run status, customers ingested, customers failed and intervals missing. Unknown date: 404. It reads from the same function (`get_summary`) as the report, so the two always agree.

## Ingestion report (`--report`)

With `--report`, the end of the run writes `reports/ingestion_<date>.md`. The file is rewritten on each run for that date, and is also written when the run fails at the weather step or another run-level error.

- **The numbers are not written by the LLM.** The heading and the three-row table (customers ingested successfully, customers failed, intervals missing) are built by code from `get_summary`, the same function behind `GET /runs/{date}`, so the report and the endpoint cannot disagree.
- **The LLM writes only the summary** (3 to 5 sentences) from facts the code gives it: the counts, whether the run was a resume or `--refetch`, how many customers were skipped as already completed, negative-read count, failed customers with their short error messages, and the customers with the most gaps.
- **LLM: `openai/gpt-oss-20b` on Groq**, called through Groq's OpenAI-compatible API. Chosen because it is free. The key is `LLM_API_KEY`; the model and endpoint can be swapped with `REPORT_MODEL` and `LLM_BASE_URL`.
- **Without a key, or if the call fails,** the file is still written with the table and a placeholder summary, and the error is logged. A report problem never fails the run.
- **To modify or delete the reports**, remove permission restrictions by doing ```sudo chown -R "$USER":"$USER" reports```

## docker-compose notes

- **Schema import:** `app/schemas/fin-schema.sql` (a schema-only dump, no data) is mounted read-only into the Postgres init directory, so one `docker compose up` creates all tables on a fresh volume.
- **API key:** `LLM_API_KEY` is passed from your shell or `.env` to the app container.
- **Reports:** `./reports` is mounted into the app container.
- The app waits for Postgres to be healthy before starting.

## Trade-offs and what I'd improve

- **Retries bypass the rate limiter.** The limiter runs once per call, but retries happen inside the HTTP transport, so a burst of retries can exceed 10 requests/second and cause more 429s. A limiter inside a custom transport (every attempt waits) would fix it.
- **Sequential fetching.** About a minute for 500 customers. Async fetching within the rate limit would be faster.
- **No weather status table.** There are only 5 coordinates, so a rerun just refetches them; the weather upsert is idempotent. Weather writes per coordinate, not all-or-nothing.
- **Failed `--refetch`.** If a customer was `completed` and its refetch fails, it is marked `failed` even though earlier reads remain stored. A plain rerun retries it.
- **`running` is ambiguous** (in progress vs killed). A `started_at` column or heartbeat would help.
- **One run per date**, so no history of attempts.
- **Report summary is limited to what it is given:** only the top failures and top gap customers, so it can describe them but not every pattern in the run.
- **Not implemented:** spike detection, data-quality table, structured (JSON) logs, IaC sketch.
- **Tests** use fakes for the network and run against a real Postgres; there is no end-to-end test against the real mock.