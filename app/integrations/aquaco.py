import os
from xml.etree import ElementTree as ET
from app.fees import cents, egp
from app.integrations.base import HttpAdapter, Result

class AquaCo(HttpAdapter):
    base = os.getenv("AQUACO_URL", "http://127.0.0.1:9002")
    def call(self, operation, **fields):
        root = ET.Element("Envelope")
        body = ET.SubElement(root, "Body")
        node = ET.SubElement(body, operation)
        for key, value in fields.items():
            ET.SubElement(node, key).text = str(value)
        response = self.request("POST", self.base + "/aqua/soap", content=ET.tostring(root), headers={"Content-Type": "text/xml"})
        return ET.fromstring(response.content)
    def inquire(self, account, amount=None):
        result = self.call("Inquiry", CustomerNumber=account)
        return cents(result.findtext(".//AmountDue"))
    def pay(self, reference, account, amount, mode):
        result = self.call("Pay", TransactionId=reference, CustomerNumber=account, PaymentAmount=egp(amount), Simulation=mode)
        return self.parse(result)
    def status(self, reference):
        return self.parse(self.call("Status", TransactionId=reference))
    @staticmethod
    def parse(response):
        code = response.findtext(".//Code")
        return Result({"0": "success", "91": "pending", "404": "pending"}.get(code, "failed"), response.findtext(".//Message") or "")
