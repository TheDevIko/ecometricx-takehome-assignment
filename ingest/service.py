"""
  INGESTION SERVICE
"""
from app.clients.mock_utility_client import MockUtilityClient
from app.clients.weather_client import WeatherClient


from app.repositories import ingestion_runs

from app.repositories import customers as customers_repo
from app.repositories import meter_reads as meter_reads_repo
from app.repositories import weather_reads as weather_reads_repo

from app.logger import get_logger

from zoneinfo import ZoneInfo

from ingest.utils import count_missing
from ingest.utils import dedupe
from ingest.report import write_report

import httpx

TZ_INFO = ZoneInfo("America/Los_Angeles")

REQUESTS_PER_SECOND = 10
TIMEOUT = 3
RETRIES = 5
BACK_OFF = 0.5
STATUS_FORCELIST = [429, 503]


logger = get_logger(__name__)


class IngestionService():

  def __init__(self, date, refetch: bool = False, report: bool = False):
    self.date = date
    self.refetch = refetch
    self.report = report
    
    self.mock_utility_client = MockUtilityClient(
      timeout=TIMEOUT, 
      retries=RETRIES, 
      back_off=BACK_OFF, 
      requests_per_second=REQUESTS_PER_SECOND,
      status_force_list=STATUS_FORCELIST
    )

    self.weather_client = WeatherClient()

    self.ingestion_run_id = ingestion_runs.generate(date=self.date)

    self.completed_ids = set() if self.refetch else meter_reads_repo.get_completed(self.ingestion_run_id)
    self.seen_coords = set()


  def run(self):
    if self.report:
      status, error = 'completed', None

    try:
      logger.info(f"Ingestion run has started, Ingestion date: {self.date}, Refetch: {self.refetch}")
      self._ingest_customers()

      customer_ids_coords = customers_repo.get_ids_and_coords()

      self._ingest_meter_reads(customer_ids_coords=customer_ids_coords)
      self._ingest_weather_reads()

      ingestion_runs.update(id=self.ingestion_run_id, status='completed')
      logger.info(f"Ingestion run completed")
      
    except Exception as e:
      if self.report:
        status, error = 'failed', str(e)

      ingestion_runs.update(self.ingestion_run_id, status='failed')
      logger.error(f"Ingestion run failed")

    finally:
      if self.report:
        self._write_report(status, error)


  def _ingest_customers(self):
    page = 1
    page_size = 100

    while page is not None:

      try:
        fetched_customers = self.mock_utility_client.fetch_customers(
          page=page, 
          page_size=page_size
        )

        customers = [
          (
            customer["id"],
            customer["meter_id"],
            customer["city"],
            customer["state"],
            customer["lat"],
            customer["lon"],
            customer["timezone"],
          )
          for customer in fetched_customers['items']
        ]

        customers_repo.ingest(customers)

        logger.info(f"Upsert successful for {page_size} customers")

        page = fetched_customers['next_page']

      except Exception as e:
        logger.error(f"Upsert failed: {e}")
        logger.exception(e)


  def _ingest_meter_reads(self, customer_ids_coords):

    logger.info("Ingesting Meter Reads")

    for customer_id, latitude, longitude in customer_ids_coords:

      # Collect Unique Coordinates
      if not (latitude, longitude) in self.seen_coords:
        self.seen_coords.add((latitude, longitude))

      if customer_id in self.completed_ids:
        continue

      try:

        fetched_meter_reads = self.mock_utility_client.fetch_customer_meter_reads(
          customer_id=customer_id,
          date=self.date
        )

        #Destructure fetched reads
        meter_reads = [
          (
            fetched_meter_reads['meter_id'],
            read['interval_start'],
            read['kwh'],
            read['revision']
          )
          for read in fetched_meter_reads['reads']
        ]

        deduped_reads = dedupe(meter_reads)
        deduped_count = len(deduped_reads)
        missing_intervals = count_missing(self.date, TZ_INFO, deduped_reads)
        negative_reads = sum(1 for _, _, kwh, _ in deduped_reads if kwh < 0)

        #Parallel ingestion for meter_reads and meter_reads_ingestion_status
        
        meter_reads_repo.ingest(
          meter_reads=deduped_reads,
          ingestion_run_id=self.ingestion_run_id,
          customer_id=customer_id,
          status='completed',
          reads_ingested=deduped_count,
          missing_intervals=missing_intervals,
          negative_reads=negative_reads
        )
        
        logger.info(f"Ingest successful for Customer ID: {customer_id}, Reads Ingested: {deduped_count}, Missing Intervals: {missing_intervals}, Negative Reads: {negative_reads}")

      except Exception as e:
        meter_reads_repo.mark_failed_ingestion(
          ingestion_run_id=self.ingestion_run_id,
          customer_id=customer_id,
          missing_intervals=0,
          error_message=self._summarize_error(e)
        )
        
        logger.error(f"Ingest failed for Customer ID: {customer_id}")
        logger.exception(e)


  def _ingest_weather_reads(self):

    weather_reads = []

    logger.info("Ingesting Weather Reads")

    for latitude, longitude in self.seen_coords: # Duplicate Coords removed

      try:
        fetched_weathers = self.weather_client.fetch_weather(
          latitude=latitude,
          longitude=longitude,
          date=self.date,
          tz_info=TZ_INFO
        )

        for hourly in fetched_weathers['hourly']:
          weather_reads.append((
            fetched_weathers['latitude'],
            fetched_weathers['longitude'],
            hourly['observed_at_hour_utc'],
            hourly['temperature_2m_c'],
            hourly['relative_humidity_2m'],
            hourly['precipitation_mm'],
            hourly['wind_speed_10m_kmh'],
            hourly['cloud_cover_percent']
          ))

        reads_count = len(weather_reads) 

        weather_reads_repo.ingest(weather_reads)
        logger.info(f"Ingest successful for Coords: ({ latitude }, { longitude }), Reads Ingested: {reads_count}")
        
        weather_reads.clear()

      except Exception as e:

        logger.error(f"Ingest failed for Coords: ({ latitude }, { longitude })")
        logger.exception(e)
        raise


  def _write_report(self, status, error):
    try:
      path = write_report(
        date=str(self.date),
        summary=ingestion_runs.get_summary(self.date),
        context={
          "refetch": self.refetch,
          "skipped_completed": len(self.completed_ids),
          "weather_coordinates": len(self.seen_coords),
          "run_status": status,
          "error": error,
        },
        failures=meter_reads_repo.get_failures(self.ingestion_run_id),
        worst_gaps=meter_reads_repo.get_worst_gaps(self.ingestion_run_id),
      )

      logger.info(f"Report generated succesfully at {path}")
    except Exception as e:
      logger.error(f"Report failed: {e}")


  def _summarize_error(self, e: Exception) -> str:
    if isinstance(e, httpx.HTTPStatusError):
      return f"HTTP {e.response.status_code} from utility API"
    if isinstance(e, httpx.TimeoutException):
      return "Request timed out"
    if isinstance(e, httpx.RequestError):
      return f"Network error ({type(e).__name__})"
    return f"{type(e).__name__}: {str(e)[:150]}"