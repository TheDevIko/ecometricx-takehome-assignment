from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Query

from app import db
from app.repositories import meter_reads, usage
from app.repositories import ingestion_runs
from app.repositories import customers as customers_repo

app = FastAPI(title="Meter Data Service")

# TZ_INFO = ZoneInfo("America/Los_Angeles")

def rounded(value, digits):
	return None if value is None else round(float(value), digits)


@app.get("/health")
def health() -> dict:
	return {"status": "ok", "db": "ok" if db.ping() else "unreachable"}


@app.get("/customers/{customer_id}/usage")
def get_customer_usage(
	customer_id: int,
	from_date: date = Query(alias="from"),
	to_date: date = Query(alias="to"),
	granularity: Literal["day", "hour"] = Query(default="day"),
) -> dict:
	
	customer_data = customers_repo.get_customer(customer_id) # type: ignore
	
	if not customer_data:
		raise HTTPException(404, f"Unknown customer with customer_id {customer_id}")

	if from_date > to_date:
		raise HTTPException(422, "'from' must be on or before 'to'")

	if granularity not in ("hour", "day"):
		raise ValueError("Granularity must be 'hour' or 'day'")


	tz_info = ZoneInfo(customer_data[6])

	start = datetime.combine(from_date, time.min, tzinfo=tz_info)                    # local midnight of `from`
	end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=tz_info)  

	start_utc = start.astimezone(timezone.utc)
	end_utc = end.astimezone(timezone.utc)

	result = usage.get(
		customer_id=customer_id,
		start=start_utc,
		end=end_utc,
		granularity=granularity
	)

	data = []
	for _, _, period, total_kwh, temperature_2m_c, relative_humidity_2m, precipitation_mm, wind_speed_10m_kmh, cloud_cover_percent in result:

		if granularity == "day":
			period_out = period.date().isoformat()
		else:
			period_out = period.astimezone(tz_info).isoformat()

		weather = None if temperature_2m_c is None else {
			"temperature_2m_c": rounded(temperature_2m_c, 6),
			"relative_humidity_2m": rounded(relative_humidity_2m, 2),
			"precipitation_mm": rounded(precipitation_mm, 2),
			"wind_speed_10m_kmh": rounded(wind_speed_10m_kmh, 6),
			"cloud_cover_percent": rounded(cloud_cover_percent, 1),
		}

		data.append({
			"period": period_out,
			"total_kwh": round(float(total_kwh), 3),
			"weather": weather,
		})


	return {
		"customer_id": customer_id,
		"granularity": granularity,
		"timezone": str(tz_info),
		"data": data
	}


"""
OUTPUT
1. The number of customers that were ingested successfully.
2. The number of customers that failed.
3. The number of intervals that are missing.
"""
@app.get("/runs/{date}")
def runs(
	date: date
) -> dict: 

	ingestion_run_id = ingestion_runs.get_run_id(date) 
	
	if not ingestion_run_id:
		raise HTTPException(404, f"No ingestion data for {date}")

	status = ingestion_runs.get_run_status(date)
	completed = ingestion_runs.get_ingest_count(date, 'completed')
	failed = ingestion_runs.get_ingest_count(date, 'failed')
	missing_intervals = ingestion_runs.get_missing_interval_count(date)
	negative_reads = ingestion_runs.get_negative_reads_count(date)

	return {
		"run_date": date,
		"status": status,
		"customers_ingested": completed,
		"customers_failed": failed,
		"missing_intervals": missing_intervals,
		"negative_reads": negative_reads
	}
