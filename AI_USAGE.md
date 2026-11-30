# AI Usage

## Tools used while developing

| Tool | Used for |
|---|---|
| Claude | Test scripts; requests rate limiter; requirements analysis; polishing database schema design; code polish; debugging and code analysis; design discussion for ingestion status tracking, resume and `--refetch`; usage endpoint SQL review; README and AI_USAGE drafts; ingestion report design |
| ChatGPT | Polishing database schema design; recalling language-specific coding syntax; library / API usage |
| Brave Leo | Recalling language-specific coding syntax |

## AI used by the running service

| Model | Used for |
|---|---|
| `openai/gpt-oss-20b` via the Groq API (free tier) | Writes the short summary paragraph of the optional ingestion report (`--report`). It never writes the numbers table, which is built by code from the database. |

The API key is read from the `LLM_API_KEY` environment variable and is not committed to the repository.