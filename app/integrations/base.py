"""Common adapter contract. Protocol differences never reach Payment Service."""
from dataclasses import dataclass
from typing import Protocol
import httpx

@dataclass(frozen=True)
class Result:
    status: str
    reason: str = ""

class BillerAdapter(Protocol):
    def inquire(self, account: str, amount: int | None = None) -> int: ...
    def pay(self, reference: str, account: str, amount: int, mode: str) -> Result: ...
    def status(self, reference: str) -> Result: ...

class HttpAdapter:
    def __init__(self, timeout=10, transport=None):
        self.timeout = timeout
        self.transport = transport
        self.client = httpx.Client(timeout=timeout, transport=transport)
    def close(self):
        self.client.close()
    def request(self, method, url, **kwargs):
        response = self.client.request(method, url, **kwargs)
        response.raise_for_status()
        return response
