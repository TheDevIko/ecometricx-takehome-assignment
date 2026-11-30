import json
import logging
import os
from pathlib import Path

from openai import OpenAI

from app.config import LLM_API_KEY

logger = logging.getLogger(__name__)

MODEL = "openai/gpt-oss-20b"   # check Groq's current model list
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", "reports"))

SYSTEM = (
	"You write the summary section of a data ingestion report. "
	"Write 3 to 5 plain sentences about how the run went, using only the facts given. "
	"Do not invent anything. Do not include a table or a heading, and do not repeat the counts as a list."
)


def _table(date, summary):
	return (
		f"# Ingestion Report: {date}\n\n"
		"| Measure | Value |\n|---|---|\n"
		f"| Customers ingested successfully | {summary['ingested']} |\n"
		f"| Customers failed | {summary['failed']} |\n"
		f"| Intervals missing | {summary['missing']} |\n\n"
	)


def _summarize(facts, client):
	response = client.chat.completions.create(
		model=MODEL,
		max_tokens=300,
		messages=[
			{"role": "system", "content": SYSTEM},
			{"role": "user", "content": json.dumps(facts, default=str)},
		],
	)
	return response.choices[0].message.content.strip()


def write_report(date, summary, context, failures, worst_gaps, client=None):
	"""summary: {'ingested', 'failed', 'missing'} from the same query as GET /runs/{date}.
	context: refetch, skipped_completed, weather_coordinates, run_status, error.
	failures: [(customer_id, error_message)], worst_gaps: [(customer_id, missing)]."""
	text = _table(date, summary)

	try:
		client = client or OpenAI(
			api_key=LLM_API_KEY,
			base_url="https://api.groq.com/openai/v1",
		)
		
		facts = {
			"date": date, **summary, **context,
			"failed_customers": failures[:10],
			"customers_with_most_gaps": worst_gaps[:5],
		}
		text += "## Summary\n\n" + _summarize(facts, client) + "\n"

	except Exception as e:                    # never fail the run over the report
		logger.error(f"LLM summary unavailable: {e}")
		text += "## Summary\n\n_Summary unavailable (LLM call failed or no API key set)._\n"

	REPORTS_DIR.mkdir(parents=True, exist_ok=True)
	path = REPORTS_DIR / f"ingestion_{date}.md"
	path.write_text(text)
	
	return path