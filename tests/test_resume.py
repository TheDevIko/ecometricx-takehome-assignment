import pytest

from tests.helpers import FakeUtilityClient, scalar

COMPLETED = "SELECT COUNT(*) FROM meter_reads_ingestion_status WHERE status = 'completed'"
FAILED = "SELECT COUNT(*) FROM meter_reads_ingestion_status WHERE status = 'failed'"


def test_resume_skips_completed_customers(make_service):
  # Run 1: "killed" while fetching customer 3, after customers 1 and 2 finished
  service, _, _ = make_service(utility=FakeUtilityClient(die_on=3))
  with pytest.raises(KeyboardInterrupt):
    service.run()

  assert scalar(COMPLETED) == 2
  assert scalar("SELECT status FROM ingestion_runs") == "running"   # a kill leaves the run 'running'

  # Run 2: same command again
  service, utility, _ = make_service()
  service.run()

  assert sorted(utility.read_calls) == [3, 4, 5]      # customers 1 and 2 were not downloaded again
  assert scalar(COMPLETED) == 5
  assert scalar("SELECT COUNT(*) FROM meter_reads") == 5 * 96     # no duplicates
  assert scalar("SELECT COUNT(*) FROM ingestion_runs") == 1       # same run row reused
  assert scalar("SELECT status FROM ingestion_runs") == "completed"


def test_failed_customers_are_retried_on_the_next_run(make_service):
  service, _, _ = make_service(utility=FakeUtilityClient(fail_ids=[2]))
  service.run()

  assert scalar(COMPLETED) == 4
  assert scalar(FAILED) == 1
  assert scalar("SELECT status FROM ingestion_runs") == "completed"   # per-customer failures don't fail the run

  service, utility, _ = make_service()
  service.run()

  assert utility.read_calls == [2]                    # only the failed customer is fetched again
  assert scalar(COMPLETED) == 5
  assert scalar(FAILED) == 0


def test_refetch_downloads_everyone_again(make_service):
  service, _, _ = make_service()
  service.run()

  service, utility, _ = make_service(refetch=True)
  service.run()

  assert sorted(utility.read_calls) == [1, 2, 3, 4, 5]
  assert scalar("SELECT COUNT(*) FROM meter_reads") == 5 * 96