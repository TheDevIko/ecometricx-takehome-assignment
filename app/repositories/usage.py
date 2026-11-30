from typing import Literal

from app import db

# , granularity: Literal["hour", "day"] = "hour"

def period_expr(col, granularity):
  if granularity == "day":
    return f"DATE_TRUNC('day', {col} AT TIME ZONE c.timezone)"   # California calendar day
  return f"DATE_TRUNC('hour', {col})"                            # whole-hour offsets, so UTC hour is fine

def get(customer_id, start, end, granularity):

  query = f"""
    WITH meter_usage AS (
      SELECT
        c.customer_id,
        c.meter_id,
        c.city,
        c.latitude,
        c.longitude,
        c.timezone,
        { period_expr("mr.interval_start", granularity) } AS period,
        SUM(mr.kwh) AS total_kwh
      FROM customers c
      JOIN meter_reads mr
        ON c.meter_id = mr.meter_id
      WHERE
        c.customer_id = %s
        AND mr.interval_start >= %s
        AND mr.interval_start < %s
      GROUP BY
        c.customer_id,
        c.meter_id,
        c.city,
        c.latitude,
        c.longitude,
        c.timezone,
        period
    ),
    weather_summary AS (
      SELECT
        c.customer_id,
        { period_expr("wr.observed_at", granularity) } AS period,
        AVG(wr.temperature_2m_c) AS avg_temperature_c,
        AVG(wr.relative_humidity_2m) AS avg_relative_humidity_2m,
        SUM(wr.precipitation_mm) AS total_precipitation_mm,
        AVG(wr.wind_speed_10m_kmh) AS avg_wind_speed_10m_kmh,
        AVG(wr.cloud_cover_percent) AS avg_cloud_cover_percent
      FROM customers c
      JOIN weather_reads wr
        ON c.latitude = wr.latitude
        AND c.longitude = wr.longitude
      WHERE
        c.customer_id = %s
        AND wr.observed_at >= %s
        AND wr.observed_at < %s
      GROUP BY c.customer_id, period
    )
    SELECT
      mu.customer_id,
      mu.timezone,
      mu.period,
      mu.total_kwh,
      ws.avg_temperature_c,
      ws.avg_relative_humidity_2m,
      ws.total_precipitation_mm,
      ws.avg_wind_speed_10m_kmh,
      ws.avg_cloud_cover_percent
    FROM meter_usage mu
    LEFT JOIN weather_summary ws
      ON mu.customer_id = ws.customer_id
      AND mu.period = ws.period
    ORDER BY mu.period;
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query, # type: ignore
        params=(
          customer_id,
          start,
          end,
          customer_id,
          start,
          end,
        )
      )

      return cursor.fetchall()
      