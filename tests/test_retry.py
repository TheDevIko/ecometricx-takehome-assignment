import httpx
import pytest

from app.clients.mock_utility_client import MockUtilityClient

RETRIES = 5


def scripted(*steps):
  """Handler that plays `steps` in order (the last one repeats). A step is a status code or 'timeout'."""
  calls = []

  def handler(request):
    step = steps[min(len(calls), len(steps) - 1)]
    calls.append(request)

    if step == "timeout":
      raise httpx.ReadTimeout("timed out", request=request)
    if step == 200:
      return httpx.Response(200, json={"ok": True})
    if step == 429:
      return httpx.Response(429, headers={"Retry-After": "0"})
    return httpx.Response(step)

  return handler, calls


def make_client(handler):
  return MockUtilityClient(
    base_url="http://utility.test",
    timeout=1,
    retries=RETRIES,
    back_off=0,                       # no waiting between retries in tests
    requests_per_second=1000,
    status_force_list=[429, 503],
    transport=httpx.MockTransport(handler),
  )


def test_503_is_retried_until_success():
  handler, calls = scripted(503, 503, 200)
  client = make_client(handler)

  assert client.fetch_customer_meter_reads(1, "2026-11-02") == {"ok": True}
  assert len(calls) == 3


def test_429_is_retried_until_success():
  handler, calls = scripted(429, 200)
  client = make_client(handler)

  assert client.fetch_customer_meter_reads(1, "2026-11-02") == {"ok": True}
  assert len(calls) == 2


def test_timeout_is_retried_until_success():
  handler, calls = scripted("timeout", 200)
  client = make_client(handler)

  assert client.fetch_customer_meter_reads(1, "2026-11-02") == {"ok": True}
  assert len(calls) == 2


def test_gives_up_after_max_retries():
  handler, calls = scripted(503)                      # always 503
  client = make_client(handler)

  with pytest.raises(Exception):                      # exact type depends on httpx-retries version
    client.fetch_customer_meter_reads(1, "2026-11-02")

  assert len(calls) == RETRIES + 1                    # first try + RETRIES retries


def test_404_is_not_retried():
  handler, calls = scripted(404)
  client = make_client(handler)

  with pytest.raises(httpx.HTTPStatusError):
    client.fetch_customer_meter_reads(1, "2026-11-02")

  assert len(calls) == 1


def test_customers_endpoint_is_retried_too():
  handler, calls = scripted(503, 200)
  client = make_client(handler)

  assert client.fetch_customers(page=1, page_size=100) == {"ok": True}
  assert len(calls) == 2


def test_every_request_has_a_timeout():
  client = make_client(scripted(200)[0])
  assert client.client.timeout == httpx.Timeout(1)