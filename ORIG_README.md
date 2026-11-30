# Meter-Data Ingestion Service: starter repo

This repo gives you the boring setup so you can spend your time on the interesting parts. Read the assignment brief first; this README only covers what's already here and how to run it.

## What's already done

| Piece | Where |
| --- | --- |
| Postgres 16, the mock utility API and an empty app service, wired together | `docker-compose.yml` |
| A FastAPI app with `GET /health` (also checks the database) | `app/main.py` |
| A database connection helper | `app/db.py` |
| An `ingest` command that parses `--date` and does nothing else | `ingest/__main__.py` |
| pytest, with two smoke tests | `tests/` |
| The mock's OpenAPI spec and sample responses | `docs/` |

## What's yours

Everything the brief asks for: the database schema, the API client (rate limit, timeouts, retries), idempotent storage, resuming, data checks, the weather data, both endpoints, your tests and your README. Change or replace anything in this repo, including the dependencies and the structure. Add migrations, libraries or folders as you see fit.

## What you need

- Docker Desktop (Windows or Mac) or Docker Engine (Linux), with **Docker Compose 2.24 or newer**. Check with `docker compose version`.
- About 2 GB of free disk space.
- On Windows, use Docker Desktop with the WSL 2 backend.

## Before you start: load the mock image (once)

The mock utility API comes as a Docker image file next to this repo, not from a registry. Pick the file that matches your computer:

| Your computer | File |
| --- | --- |
| Windows PC, Linux PC, Intel Mac | `mock-utility-api-1.0-amd64.tar.gz` |
| Apple Silicon Mac (M1, M2, M3, M4) | `mock-utility-api-1.0-arm64.tar.gz` |

Not sure? Run `docker info --format '{{.Architecture}}'`. `x86_64` means amd64. `aarch64` means arm64.

```bash
docker load -i mock-utility-api-1.0-amd64.tar.gz
docker image ls ecmx/mock-utility-api     # should show the tag 1.0
```

You only do this once. Keep the image file outside your repo: don't commit it.

## Getting started

```bash
cp .env.example .env
docker compose up --build
```

Then:

- App: http://localhost:8000/health
- Mock utility API docs: http://localhost:8080/docs
- Postgres: `localhost:5432`, user / password / database all `meter`

Run the ingestion command and the tests inside the app container (in a second terminal, while `docker compose up` is running):

```bash
docker compose run --rm app python -m ingest --date 2026-11-01
docker compose run --rm app pytest
```

## The mock utility API

- `GET /customers?page=1&page_size=50` returns customers in pages (max 100 per page). Each customer has a `meter_id`, a city and `lat`/`lon`.
- `GET /customers/{id}/reads?date=YYYY-MM-DD` returns one local California day of 15-minute reads.
- Data exists for **2026-10-28 to 2026-11-04**. Other dates return 404.
- `date` is a local California date (America/Los_Angeles). `interval_start` is always UTC.
- A read is identified by its meter and `interval_start`. A higher `revision` means a corrected value for the same interval.
- See `docs/sample_reads_2026-11-01.json` for a full response. Look at how many reads that day has.

The mock is unreliable on purpose (rate limits, errors, slow responses, duplicates). The brief lists how. Don't change the mock; build your service so it copes. We'll run your code against the default settings.

## Tips

- **Plan for the rate limit.** 500 customers at 10 requests per second is close to one minute per date, before any retries. Make sure your tests don't depend on the real mock running at full size.
- **Turning faults down while you build is fine.** For example: `FAIL_503_RATE=0 HANG_RATE=0 docker compose up`. Turn them back on (just `docker compose up`) before you finish, and check your service still copes.
- **Start fresh.** `docker compose down -v` deletes the database volume. Restarting the mock (`docker compose restart mock-utility-api`) resets its memory.
- **Weather.** Any weather API is fine. Open-Meteo's historical API (https://open-meteo.com/en/docs/historical-weather-api) needs no API key and returns hourly data for a latitude and longitude.
- **Short on time?** A smaller service that works reliably is better than a bigger one that doesn't. Do the required parts first, and write in your README what you skipped and why.

## If something doesn't start

| Problem | Fix |
| --- | --- |
| `pull access denied` or `No such image: ecmx/mock-utility-api:1.0` | You haven't loaded the mock image yet. See "Before you start". |
| `port is already allocated` or `address already in use` | Something on your computer already uses that port (often a local Postgres on 5432). Set `DB_PORT`, `APP_PORT` or `MOCK_PORT` in `.env`, for example `DB_PORT=5433`. |
| `env_file ... path` or `additional property path is not allowed` | Your Docker Compose is older than 2.24. Update Docker Desktop. |
| A warning that the image platform doesn't match your host | You loaded the other architecture's file. Load the right one. It still works, just slower. |
| `exec format error` | Same cause as above, on Linux without emulation. Load the right file. |

## Questions

If something in the brief is unclear, email catalin@ecometricx.com. Asking a good question is fine and won't count against you. If you make an assumption instead, write it in your README.
