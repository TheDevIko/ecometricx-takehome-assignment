from app.repositories import ingestion_runs
from app.repositories import meter_reads as meter_reads_repo
from ingest.utils import dedupe
from tests.helpers import DATE, FakeUtilityClient, fetch_all, scalar

TS = "2026-11-02T08:00:00Z"
TS2 = "2026-11-02T08:15:00Z"


def store(run_id, rows, customer_id=1):
  meter_reads_repo.ingest(
    meter_reads=rows,
    ingestion_run_id=run_id,
    customer_id=customer_id,
    status="completed",
    reads_ingested=len(rows),
    missing_intervals=0,
    negative_reads=0,
  )


def test_same_reads_stored_twice_leave_one_copy(clean_db):
  run_id = ingestion_runs.generate(date=DATE)
  rows = [("MTR-1", TS, 0.5, 1), ("MTR-1", TS2, 0.6, 1)]

  store(run_id, rows)
  store(run_id, rows)

  assert scalar("SELECT COUNT(*) FROM meter_reads") == 2
  assert scalar("SELECT COUNT(*) FROM meter_reads_ingestion_status") == 1


def test_higher_revision_overwrites(clean_db):
  run_id = ingestion_runs.generate(date=DATE)
  store(run_id, [("MTR-1", TS, 0.5, 1)])
  store(run_id, [("MTR-1", TS, 0.9, 2)])

  assert fetch_all("SELECT kwh, revision FROM meter_reads") == [(0.9, 2)]


def test_lower_revision_does_not_overwrite(clean_db):
  run_id = ingestion_runs.generate(date=DATE)
  store(run_id, [("MTR-1", TS, 0.9, 2)])
  store(run_id, [("MTR-1", TS, 0.5, 1)])

  assert fetch_all("SELECT kwh, revision FROM meter_reads") == [(0.9, 2)]


def test_generate_reuses_the_run_for_the_same_date(clean_db):
  assert ingestion_runs.generate(date=DATE) == ingestion_runs.generate(date=DATE)
  assert scalar("SELECT COUNT(*) FROM ingestion_runs") == 1


def test_dedupe_collapses_exact_duplicates():
  rows = [("MTR-1", TS, 0.5, 1), ("MTR-1", TS, 0.5, 1)]
  assert dedupe(rows) == [("MTR-1", TS, 0.5, 1)]


def test_dedupe_keeps_highest_revision():
  rows = [("MTR-1", TS, 0.5, 1), ("MTR-1", TS, 0.9, 2)]
  assert dedupe(rows) == [("MTR-1", TS, 0.9, 2)]


def test_duplicate_reads_in_one_response_are_stored_once(make_service):
  service, _, _ = make_service(utility=FakeUtilityClient(customer_ids=(1,), duplicate_reads=True))
  service.run()

  assert scalar("SELECT COUNT(*) FROM meter_reads") == 96
  assert scalar("SELECT reads_ingested FROM meter_reads_ingestion_status") == 96


def test_rerunning_the_whole_service_adds_nothing(make_service):
  def counts():
    return (
      scalar("SELECT COUNT(*) FROM meter_reads"),
      scalar("SELECT COUNT(*) FROM meter_reads_ingestion_status"),
      scalar("SELECT COUNT(*) FROM weather_reads"),
      scalar("SELECT COUNT(*) FROM customers"),
    )

  service, _, _ = make_service()
  service.run()
  first = counts()
  assert first[:2] == (5 * 96, 5)      # reads and status rows
  assert first[3] == 5                 # customers
  assert first[2] > 0                  # weather was stored

  service, _, _ = make_service(refetch=True)
  service.run()
  assert counts() == first             # the actual idempotency check