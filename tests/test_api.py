import pytest
from fastapi.testclient import TestClient

from app.main import app            

client = TestClient(app)

PARAMS = {"from": "2026-11-02", "to": "2026-11-02"}


@pytest.fixture
def ingested(make_service):
  """Ingests 5 fake customers (96 reads of 0.1 kWh each) and fake weather for 2026-11-02."""
  service, _, _ = make_service()
  service.run()


def get_usage(granularity, customer_id=1, **params):
  return client.get(
    f"/customers/{customer_id}/usage",
    params={**PARAMS, **params, "granularity": granularity},
  )


def test_usage_day_returns_one_california_day(ingested):
  r = get_usage("day")
  data = r.json()["data"]

  assert r.status_code == 200
  assert len(data) == 1                              # this was [] when the append sat under the else
  assert data[0]["period"] == "2026-11-02"
  assert data[0]["total_kwh"] == pytest.approx(96 * 0.1)


def test_usage_day_total_matches_hourly_sum(ingested):
  day = get_usage("day").json()["data"]
  hours = get_usage("hour").json()["data"]

  assert len(hours) == 24
  assert day[0]["total_kwh"] == pytest.approx(sum(h["total_kwh"] for h in hours))


def test_usage_hour_periods_are_california_time(ingested):
  hours = get_usage("hour").json()["data"]

  assert hours[0]["period"] == "2026-11-02T00:00:00-08:00"


def test_usage_weather_values_are_numbers(ingested):
  for granularity in ("hour", "day"):
    weather = get_usage(granularity).json()["data"][0]["weather"]

    assert isinstance(weather["temperature_2m_c"], float)     # not a string like "15.000000"
    assert isinstance(weather["precipitation_mm"], float)


def test_usage_no_data_in_range_is_empty(ingested):
  r = get_usage("day", **{"from": "2026-11-03", "to": "2026-11-03"}) # type: ignore

  assert r.status_code == 200
  assert r.json()["data"] == []


def test_usage_unknown_customer_is_404(ingested):
  assert get_usage("day", customer_id=999).status_code == 404