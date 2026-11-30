from http import HTTPStatus
from typing import Iterable

from app import config
from app.clients.rate_limiter import RateLimiter
from app.logger import get_logger

from httpx_retries import Retry, RetryTransport

import httpx


logger = get_logger(__name__)

"""
  TODO: Rate Limiter And Call Fail Backoff
"""
class MockUtilityClient:

  def __init__(
    self, 
    base_url: str = config.UTILITY_API_BASE_URL, 
    timeout: int | None = 3,
    retries: int = 5, 
    back_off: float = 0.5, 
    requests_per_second: int = 10,
    status_force_list: Iterable[HTTPStatus | int] = [],
    transport: httpx.BaseTransport | None = None,   # tests only
  ):

    retry = Retry(
      total=retries,
      backoff_factor=back_off,
      status_forcelist=status_force_list,
      respect_retry_after_header=True
    )

    self.rate_limiter = RateLimiter(requests_per_second=requests_per_second)
    self.timeout = httpx.Timeout(timeout)

    self.client = httpx.Client(
      transport=RetryTransport(transport=transport, retry=retry),
      timeout=timeout
    )

    self.base_url = base_url
    self.back_off = back_off
    self.last_request_time = 0


  # def fetch_customers(self, page, page_size):
  #   self.rate_limiter.wait()

  #   try:
  #     response = self.client.get(f"{self.base_url}/customers",
  #       params={
  #         "page": page,
  #         "page_size": page_size
  #       }
  #     )

  #     response.raise_for_status()

  #     return response.json()
    
  #   except httpx.HTTPStatusError as e:
  #     logger.error(f"{e}")

  #   except httpx.TimeoutException as e:
  #     logger.error(f"{e}")
  #     raise

  #   except httpx.RequestError as e:
  #     logger.error(f"{e}")
  #     print(f"[REQUEST ERROR] {e}")
  #     raise


  # def fetch_customer_meter_reads(self, customer_id, date):
  #   self.rate_limiter.wait()

  #   try:
  #     response = self.client.get(f"{self.base_url}/customers/{customer_id}/reads",
  #       params={
  #         "date": date,
  #       }
  #     )

  #     response.raise_for_status()

  #     return response.json()
    
  #   except httpx.HTTPStatusError as e:
  #     print(
  #       f"[HTTP ERROR] Status: {e.response.status_code} "
  #       f"| URL: {e.request.url}"
  #     )
  #     raise

  #   except httpx.TimeoutException as e:
  #     print(f"[TIMEOUT] Request timed out: {e}")
  #     raise

  #   except httpx.RequestError as e:
  #     print(f"[REQUEST ERROR] {e}")
  #     raise


  def fetch_customers(self, page, page_size):
    self.rate_limiter.wait()

    response = self.client.get(f"{self.base_url}/customers",
      params={
        "page": page,
        "page_size": page_size
      }
    )

    response.raise_for_status()

    return response.json()


  def fetch_customer_meter_reads(self, customer_id, date):
    self.rate_limiter.wait()

    response = self.client.get(f"{self.base_url}/customers/{customer_id}/reads",
      params={
        "date": date,
      }
    )

    response.raise_for_status()

    return response.json()


