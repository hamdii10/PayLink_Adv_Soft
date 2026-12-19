import os
from app.integrations.base import HttpAdapter, Result

class TopUpNet(HttpAdapter):
    base = os.getenv("TOPUPNET_URL", "http://127.0.0.1:9003")
    callback = os.getenv("PAYLINK_CALLBACK_URL", "http://127.0.0.1:8000/callbacks/topupnet")
    def inquire(self, account, amount=None):
        data = self.request("POST", self.base + "/topup/inquiry", json={"phone": account, "piasters": amount or 10000}).json()
        return int(data["piasters"])
    def pay(self, reference, account, amount, mode):
        data = self.request("POST", self.base + "/topup/pay", json={"reference": reference, "phone": account, "piasters": amount,
                           "callback_url": self.callback, "mode": mode}).json()
        return Result("pending" if data["status"] == "accepted" else data["status"], data.get("reason", ""))
    def status(self, reference):
        data = self.request("GET", self.base + "/topup/status/" + reference).json()
        return Result(data["status"], data.get("reason", ""))
