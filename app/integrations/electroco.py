"""ElectroCo API v1: REST JSON, amounts expressed as EGP strings."""
import os
from app.fees import cents, egp
from app.integrations.base import HttpAdapter, Result

class ElectroCo(HttpAdapter):
    base = os.getenv("ELECTROCO_URL", "http://127.0.0.1:9001")
    def inquire(self, account, amount=None):
        data = self.request("POST", self.base + "/electro/v1/inquiry", json={"meter_number": account}).json()
        return cents(data["amount"])
    def pay(self, reference, account, amount, mode):
        data = self.request("POST", self.base + "/electro/v1/pay", json={
            "reference": reference, "meter_number": account, "amount": egp(amount), "mode": mode}).json()
        return Result(data["status"], data.get("reason", ""))
    def status(self, reference):
        data = self.request("GET", self.base + "/electro/v1/status/" + reference).json()
        return Result(data["status"], data.get("reason", ""))
