from zoneinfo import ZoneInfo

from retry_requests import retry
from datetime import date, datetime, timedelta, timezone

import openmeteo_requests
import requests_cache
import httpx


class WeatherClient:

  WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

  # Setup the Open-Meteo API client with cache and retry on error
  def __init__(
    self, 
    cache_expire_after: int = 3600, 
    session_retries: int = 5, 
    backoff_factor: float = 0.2
  ):

    self.cache_session = requests_cache.CachedSession('.cache', expire_after = cache_expire_after)
    self.retry_session = retry(self.cache_session, retries = session_retries, backoff_factor = backoff_factor)
    self.openmeteo = openmeteo_requests.Client(session = self.retry_session) # type: ignore


  def fetch_weather(self, latitude, longitude, date: date, tz_info: ZoneInfo):
    # Make sure all required weather variables are listed here
    # The order of variables in hourly or daily is important to assign them correctly below
    params = {
      "latitude": latitude,
      "longitude": longitude,
      "hourly": ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m", "cloud_cover"],
      "timezone": tz_info,
      "start_date": date.isoformat(),
      "end_date": date.isoformat(),
    }

    responses = self.openmeteo.weather_api(self.WEATHER_API_URL, params = params)

    # Process first location. Add a for-loop for multiple locations or weather models
    response = responses[0]

    hourly = response.Hourly()
    start = hourly.Time() # type: ignore         # unix seconds, always UTC
    step = hourly.Interval() # type: ignore

    
    return {
      "latitude": latitude,
      "longitude": longitude,
      "hourly": [
        {
          "observed_at_hour_utc": datetime.fromtimestamp(start + i * step, tz=timezone.utc), # Time Recorded
          "temperature_2m_c": temp,
          "relative_humidity_2m": rel_hum,
          "precipitation_mm": precip,
          "wind_speed_10m_kmh": wind_spd,
          "cloud_cover_percent": cloud_cov
        }
        for i, (temp, rel_hum, precip, wind_spd, cloud_cov) in enumerate(zip(
          hourly.Variables(0).ValuesAsNumpy().tolist(), # type: ignore
          hourly.Variables(1).ValuesAsNumpy().tolist(), # type: ignore
          hourly.Variables(2).ValuesAsNumpy().tolist(), # type: ignore
          hourly.Variables(3).ValuesAsNumpy().tolist(), # type: ignore
          hourly.Variables(4).ValuesAsNumpy().tolist(), # type: ignore
          strict=True
        ))
      ]
    }















