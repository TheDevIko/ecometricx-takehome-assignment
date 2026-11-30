from datetime import date, datetime, timedelta, timezone

from app import db

DATE = date(2026, 11, 2)
DAY_START = datetime(2026, 11, 2, 8, 0, tzinfo=timezone.utc)   # local midnight (PST) in UTC
LAT, LON = 37.3382, -121.8863


def fetch_all(sql, params=None):
  with db.connect() as conn, conn.cursor() as cur:
    cur.execute(sql, params)
    return cur.fetchall()


def scalar(sql, params=None):
  return fetch_all(sql, params)[0][0]


def iso(dt):
  return dt.isoformat().replace("+00:00", "Z")


class FakeUtilityClient:
  """Stands in for MockUtilityClient and records every reads fetch."""

  def __init__(self, customer_ids=(1, 2, 3, 4, 5), die_on=None, fail_ids=(), duplicate_reads=False):
    self.customer_ids = customer_ids
    self.die_on = die_on                  # simulates the process being killed
    self.fail_ids = set(fail_ids)         # simulates a customer failing after retries
    self.duplicate_reads = duplicate_reads
    self.read_calls = []

  def fetch_customers(self, page, page_size):
    return {
      "items": [
        {"id": i, "meter_id": f"MTR-{i}", "city": "San Jose", "state": "CA",
         "lat": LAT, "lon": LON, "timezone": "America/Los_Angeles"}
        for i in self.customer_ids
      ],
      "next_page": None,
    }

  def fetch_customer_meter_reads(self, customer_id, date):
    self.read_calls.append(customer_id)

    if customer_id == self.die_on:
      raise KeyboardInterrupt             # not an Exception, so the service can't swallow it
    if customer_id in self.fail_ids:
      raise RuntimeError("503 from utility")

    reads = [
      {"interval_start": iso(DAY_START + timedelta(minutes=15 * i)), "kwh": 0.1, "revision": 1}
      for i in range(96)
    ]
    if self.duplicate_reads:
      reads += reads[:3]

    return {"customer_id": customer_id, "meter_id": f"MTR-{customer_id}", "reads": reads}


class FakeWeatherClient:
  def fetch_weather(self, latitude, longitude, date, tz_info):
    return {
      "latitude": latitude,
      "longitude": longitude,
      "hourly": [
        {
          "observed_at_hour_utc": DAY_START + timedelta(hours=h),
          "temperature_2m_c": 15.0,
          "relative_humidity_2m": 60,
          "precipitation_mm": 0,
          "wind_speed_10m_kmh": 5,
          "cloud_cover_percent": 20,
        }
        for h in range(24)
      ],
    }