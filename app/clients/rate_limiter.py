import time
import threading


class RateLimiter:
  def __init__(self, requests_per_second):
    self.interval = 1.0 / requests_per_second
    self.next_request_time = 0
    self.lock = threading.Lock()

  def wait(self):
    with self.lock:
      now = time.monotonic()
      wait_time = self.next_request_time - now

      if wait_time > 0:
        time.sleep(wait_time)

      self.next_request_time = time.monotonic() + self.interval