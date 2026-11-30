import pytest

from app import db
from ingest import service as service_module        # adjust to where IngestionService lives
from tests import helpers


@pytest.fixture
def clean_db():
  with db.connect() as conn, conn.cursor() as cur:
    cur.execute(
      "TRUNCATE meter_reads, weather_reads, customers, ingestion_runs RESTART IDENTITY CASCADE"
    )


@pytest.fixture
def make_service(clean_db, monkeypatch):
  """Builds an IngestionService wired to fake clients. Returns (service, utility, weather)."""

  def _make(utility=None, weather=None, date=helpers.DATE, refetch=False):
    utility = utility or helpers.FakeUtilityClient()
    weather = weather or helpers.FakeWeatherClient()

    monkeypatch.setattr(service_module, "MockUtilityClient", lambda **kwargs: utility)
    monkeypatch.setattr(service_module, "WeatherClient", lambda **kwargs: weather)

    return service_module.IngestionService(date, refetch), utility, weather

  return _make