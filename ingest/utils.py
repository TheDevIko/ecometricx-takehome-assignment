from datetime import datetime, time, timedelta, timezone


def expected_intervals(date, tz_info):
  start = datetime.combine(date, time.min, tz_info)
  end = datetime.combine(date + timedelta(days=1), time.min, tz_info)
  return (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)) // timedelta(minutes=15)


def count_missing(date, tz_info, rows):
  return expected_intervals(date, tz_info) - len(rows)


def dedupe(rows):
  best = {}

  for meter_id, interval_start, kwh, revision in rows:
    key = (meter_id, interval_start)

    if key not in best or revision > best[key][3]:
      best[key] = (meter_id, interval_start, kwh, revision)

  return list(best.values())