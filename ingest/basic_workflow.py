from app.clients.mock_utility_client import MockUtilityClient
from app.clients.rate_limiter import RateLimiter
from app.clients.weather_client import WeatherClient

from datetime import date, datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo

from app.repositories import customers as customers_repo
from app.repositories import meter_reads as meter_reads_repo
from app.repositories import weather_reads as weather_reads_repo

from app.repositories import ingestion_runs as ingestion_runs

from app.repositories import usage

# from app.logger import logger



# customer_usages = usage_rp.get_usage("1", "2026-11-02", "2026-11-03", "day")
# for id, mtr_id, city, lat, lon, tz, int_strt, kwh, tmp, hmd, prcpt, wndspd, cld_cvr in customer_usages:
#   print("Customer ID:", id)
#   print("Meter ID:", mtr_id)
#   print("City:", city)
#   print("Latitude:", lat)
#   print("Longitude:", lon)
#   print("Timezone:", tz)
#   print("Interval Start:", int_strt)
#   print("Kwh:", round(kwh, 3))
#   print("Temperature:", tmp)
#   print("Relative Humidity:", hmd)
#   print("Precipitation:", prcpt)
#   print("Wind Speed:", wndspd)
#   print("Cloud Cover:", round(cld_cvr, 2))
#   print()

# quit()



""" ================================================================================================
  Ingest Simulation With Date 2026-11-04
  DATE SUPPLIED BY INGEST COMMAND
"""
# INGESTION_DATE = "2026-11-01"
# DATE = date.fromisoformat(INGESTION_DATE)

# rate_limiter = RateLimiter(requests_per_second=10)
# mock_utility_client = MockUtilityClient(rate_limiter=rate_limiter)
# weather_client = WeatherClient()


# ingestion_run_id = ingestion_runs_repo.generate(date=DATE)


# logger.debug(msg=f"Ingestion run generated with ID '{ingestion_run_id}'")

# quit()

# tz_info = ZoneInfo("America/Los_Angeles")

# def expected_intervals(date):
#   start = datetime.combine(date, time.min, tz_info)
#   end = datetime.combine(date + timedelta(days=1), time.min, tz_info)
#   return (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)) // timedelta(minutes=15)

# def count_missing(date, rows):
#   return expected_intervals(date) - len(rows)


# def dedupe(rows):
#   best = {}

#   for meter_id, interval_start, kwh, revision in rows:
#     key = (meter_id, interval_start)

#     if key not in best or revision > best[key][3]:
#         best[key] = (meter_id, interval_start, kwh, revision)

#   return list(best.values())

""" ================================================================================================
  Ingest Customers from Mock Utility API

  SAMPLE DATA:

  {
    "items": [
      {
        "id": 1,
        "meter_id": "MTR-100037",
        "city": "Morgan Hill",
        "state": "CA",
        "lat": 37.1305,
        "lon": -121.6544,
        "timezone": "America/Los_Angeles"
      }
    ],
    "page": 1,
    "page_size": 1,
    "total": 500,
    "next_page": 2
  }

"""
# page = 1
# page_size = 100

# while page is not None:

#   fetched_customers = mock_utility_client.fetch_customers(
#     page=page, 
#     page_size=page_size
#   )

#   customers = [
#     (
#       customer["id"],
#       customer["meter_id"],
#       customer["city"],
#       customer["state"],
#       customer["lat"],
#       customer["lon"],
#       customer["timezone"],
#     )
#     for customer in fetched_customers['items']
#   ]

#   customers_repo.ingest(customers)

#   page = fetched_customers['next_page']

# quit()

""" ================================================================================================
  Ingest Meter Reads from Mock Utility API

  SAMPLE DATA:

  {
    "customer_id": 1,
    "meter_id": "MTR-100037",
    "date": "2026-11-04",
    "timezone": "America/Los_Angeles",
    "interval_minutes": 15,
    "unit": "kWh",
    "reads": [
      {
        "interval_start": "2026-11-04T08:00:00Z",
        "kwh": 0.045,
        "revision": 1
      },
      {
        "interval_start": "2026-11-04T08:15:00Z",
        "kwh": 0.047,
        "revision": 1
      } ...
    }
    
"""
# customer_ids_coords = customers_repo.get_ids_and_coords()
# seen_coords = set()
# completed_ids = set() if REFETCH else meter_reads_repo.get_completed_customer_ids(ingestion_run_id)

# for customer_id, latitude, longitude in customer_ids_coords:

#   # Collect Unique Coordinates
#   if not (latitude, longitude) in seen_coords:
#     seen_coords.add((latitude, longitude))

#   if customer_id in completed_ids:
#     continue

#   try:

#     fetched_meter_reads = mock_utility_client.fetch_customer_meter_reads(
#       customer_id=customer_id,
#       date=DATE
#     )

#     #Destructure fetched reads
#     meter_reads = [
#       (
#         fetched_meter_reads['meter_id'],
#         read['interval_start'],
#         read['kwh'],
#         read['revision']
#       )
#       for read in fetched_meter_reads['reads']
#     ]

#     #Remove duplicate records
#     deduped_reads = dedupe(meter_reads)
#     deduped_count = len(deduped_reads)
#     missing_intervals = count_missing(DATE, deduped_reads)

#     print("DONE: ", customer_id)
#     #Parallel ingestion for meter_reads and meter_reads_ingestion_status
#     meter_reads_repo.ingest(
#       meter_reads=deduped_reads,
#       ingestion_run_id=ingestion_run_id,
#       customer_id=customer_id,
#       status='completed',
#       reads_ingested=deduped_count,
#       missing_intervals=missing_intervals,
#       error_message=None
#     )
    
#   except Exception as e:
#     pass


# quit()

""" ================================================================================================
  Ingest Weather Reads from Weather API

  SAMPLE STRUCTURE:

  {
    "latitude": "",
    "longitude": "",
    "hourly": {
      "observed_at_hour_utc": "",
      "temperature_2m_c": "",
      "relative_humidity_2m": "",
      "precipitation_mm": "",
      "wind_speed_10m_kmh": "",
      "cloud_cover_percent": ""
    }
  }
"""
# weather_reads = []

# for latitude, longitude in seen_coords: # Duplicate Coords removed

#   fetched_weathers = weather_client.fetch_weather(
#     latitude=latitude,
#     longitude=longitude,
#     date=DATE
#   )

#   for hourly in fetched_weathers['hourly']:
#     weather_reads.append((
#       fetched_weathers['latitude'],
#       fetched_weathers['longitude'],
#       hourly['observed_at_hour_utc'],
#       hourly['temperature_2m_c'],
#       hourly['relative_humidity_2m'],
#       hourly['precipitation_mm'],
#       hourly['wind_speed_10m_kmh'],
#       hourly['cloud_cover_percent']
#     ))

#     weather_reads_repo.ingest(weather_reads)
