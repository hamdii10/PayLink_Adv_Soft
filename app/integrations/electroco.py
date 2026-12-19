"""ElectroCo API v2 adapter: signed REST requests and integer piasters."""
import hashlib
import hmac
import json
import os
from app.integrations.base import HttpAdapter, Result

class ElectroCo(HttpAdapter):
    base = os.getenv("ELECTROCO_URL", "http://127.0.0.1:9001")
    def signed(self, path, payload):
        body = json.dumps(payload, separators=(",", ":")).encode()
        secret = os.getenv("ELECTROCO_SECRET", "local-electro-demo-key").encode()
        signature = hmac.new(secret, body, hashlib.sha256).hexdigest()
        return self.request("POST", self.base + path, content=body, headers={
            "Content-Type": "application/json", "X-Signature": signature}).json()
    def inquire(self, account, amount=None):
        data = self.signed("/electro/v2/inquiry", {"meter_id": account})
        return int(data["due_piasters"])
    def pay(self, reference, account, amount, mode):
        data = self.signed("/electro/v2/pay", {"payment_id": reference, "meter_id": account,
                            "amount_piasters": amount, "simulation": mode})
        return Result(data["payment_state"], data.get("detail", ""))
    def status(self, reference):
        data = self.signed("/electro/v2/status", {"payment_id": reference})
        return Result(data["payment_state"], data.get("detail", ""))

