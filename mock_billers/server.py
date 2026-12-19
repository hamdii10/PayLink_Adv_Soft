"""Local simulated biller protocols. Do not use real meter/phone data."""
import asyncio
import hashlib
import hmac
import json
import os
from threading import Lock
from xml.etree import ElementTree as ET
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from app.fees import cents, egp

app = FastAPI(title="PayLink mock billers")
records = {}
lock = Lock()
SECRET = os.getenv("ELECTROCO_SECRET", "local-electro-demo-key")
CALLBACK_SECRET = os.getenv("CALLBACK_SECRET", "local-callback-demo-key")
DELAY = float(os.getenv("MOCK_CALLBACK_DELAY", "60"))

@app.get("/health")
def health():
    return {"status": "ok"}

def remember(reference, outcome, reason=""):
    with lock:
        records.setdefault(reference, {"status": outcome, "reason": reason})
        return dict(records[reference])

def lookup(reference):
    with lock:
        return dict(records.get(reference, {"status": "pending", "reason": "Not confirmed"}))

async def electro_pay(reference, amount, mode):
    if mode == "timeout":
        result = remember(reference, "success")
        await asyncio.sleep(12)
        return result
    if mode == "refuse":
        return remember(reference, "failed", "ElectroCo refused payment")
    if amount != 35000:
        return remember(reference, "failed", "Bill amount mismatch")
    return remember(reference, "success")

@app.post("/electro/v1/inquiry")
def electro_v1_inquiry(data: dict):
    return {"amount": "350.00", "meter_number": data["meter_number"]}

@app.post("/electro/v1/pay")
async def electro_v1_pay(data: dict):
    return await electro_pay(data["reference"], cents(data["amount"]), data.get("mode", "success"))

@app.get("/electro/v1/status/{reference}")
def electro_v1_status(reference: str):
    return lookup(reference)

async def signed_data(request: Request):
    body = await request.body()
    expected = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(request.headers.get("X-Signature", ""), expected):
        raise HTTPException(401, "Invalid signature")
    return json.loads(body)

@app.post("/electro/v2/inquiry")
async def electro_v2_inquiry(request: Request):
    data = await signed_data(request)
    return {"due_piasters": 35000, "meter_id": data["meter_id"]}

@app.post("/electro/v2/pay")
async def electro_v2_pay(request: Request):
    data = await signed_data(request)
    result = await electro_pay(data["payment_id"], int(data["amount_piasters"]), data.get("simulation", "success"))
    return {"payment_state": result["status"], "detail": result["reason"]}

@app.post("/electro/v2/status")
async def electro_v2_status(request: Request):
    data = await signed_data(request)
    result = lookup(data["payment_id"])
    return {"payment_state": result["status"], "detail": result["reason"]}

@app.post("/aqua/soap")
async def aqua(request: Request):
    root = ET.fromstring(await request.body())
    operation = root.find("Body")[0]
    fields = {node.tag: node.text for node in operation}
    result = ET.Element("Envelope")
    body = ET.SubElement(result, "Body")
    data = ET.SubElement(body, "Response")
    if operation.tag == "Inquiry":
        ET.SubElement(data, "AmountDue").text = egp(22500)
    else:
        reference = fields["TransactionId"]
        if operation.tag == "Status":
            outcome = lookup(reference)
        elif fields.get("Simulation") == "refuse" or cents(fields["PaymentAmount"]) > 22500:
            outcome = remember(reference, "failed", "A42: Payment refused or above water bill")
        elif fields.get("Simulation") == "timeout":
            outcome = remember(reference, "success")
            await asyncio.sleep(12)
        else:
            await asyncio.sleep(float(os.getenv("AQUA_DELAY", "2")))
            outcome = remember(reference, "success")
        ET.SubElement(data, "Code").text = {"success": "0", "pending": "91", "failed": "42"}[outcome["status"]]
        ET.SubElement(data, "Message").text = outcome["reason"]
    return Response(ET.tostring(result), media_type="text/xml")

@app.post("/topup/inquiry")
def topup_inquiry(data: dict):
    return {"piasters": int(data["piasters"])}

async def delayed_callback(reference, callback_url, outcome):
    await asyncio.sleep(DELAY)
    with lock:
        records[reference] = {"status": outcome, "reason": "TopUpNet asynchronous result"}
    payload = {"reference": reference, "status": outcome, "reason": "TopUpNet asynchronous result"}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(callback_url, json=payload, headers={"X-Callback-Secret": CALLBACK_SECRET})
    except httpx.HTTPError:
        pass  # status query or settlement can recover

@app.post("/topup/pay")
async def topup_pay(data: dict):
    ref = data["reference"]
    with lock:
        new = ref not in records
        records.setdefault(ref, {"status": "pending", "reason": ""})
    if new:
        asyncio.create_task(delayed_callback(ref, data["callback_url"], "failed" if data.get("mode") == "refuse" else "success"))
    return {"status": "accepted"}

@app.get("/topup/status/{reference}")
def topup_status(reference: str):
    return lookup(reference)

class MockComplete(BaseModel):
    reference: str
    status: str

@app.post("/mock/complete")
def complete(data: MockComplete):
    if data.status not in {"success", "failed"}:
        raise HTTPException(400, "Invalid mock outcome")
    with lock:
        records[data.reference] = {"status": data.status, "reason": "Mock manual completion"}
    return records[data.reference]
