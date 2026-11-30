from app import db


def ingest(weather_reads):

  query = """
    INSERT INTO weather_reads (
      latitude,
      longitude,
      observed_at,
      temperature_2m_c,
      relative_humidity_2m,
      precipitation_mm,
      wind_speed_10m_kmh,
      cloud_cover_percent
    )
    VALUES (%s, %s, %s, %s, %s , %s, %s, %s)
    ON CONFLICT (latitude, longitude, observed_at)
    DO UPDATE SET
      temperature_2m_c = EXCLUDED.temperature_2m_c,
      relative_humidity_2m = EXCLUDED.relative_humidity_2m,
      precipitation_mm = EXCLUDED.precipitation_mm,
      wind_speed_10m_kmh = EXCLUDED.wind_speed_10m_kmh,
      cloud_cover_percent = EXCLUDED.cloud_cover_percent
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:

      cursor.executemany(
        query=query,
        params_seq=weather_reads
      )



def get_weather_reads(latitude, longitude, start, end):

  query = """
    SELECT 
  """