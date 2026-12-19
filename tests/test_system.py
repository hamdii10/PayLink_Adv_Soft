"""The eight brief hard cases plus API/database integration tests."""
from concurrent.futures import ThreadPoolExecutor
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from app import accounts, catalog, reconciliation
from app.db import Database
from app.events import process_events
from app.integrations import Factory
from app.integrations.base import Result
from app.main import create_app
from app.payments import Payments, get_payment
from mock_billers.server import app as mock_app

class Clock:
    def __init__(self):
        self.at = 1780000000
    def __call__(self):
        return self.at

@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("AQUA_DELAY", "0")
    clock = Clock()
    db = Database(str(tmp_path / "paylink.db"))
    with TestClient(mock_app) as mock:
        def transport(request):
            if "/electro/" in request.url.path and request.url.path.endswith("/pay"):
                data = json.loads(request.content)
                if data.get("mode") == "timeout" or data.get("simulation") == "timeout":
                    raise httpx.ReadTimeout("simulated 12s response", request=request)
            response = mock.request(request.method, request.url.path, content=request.content, headers=dict(request.headers))
            return httpx.Response(response.status_code, headers=dict(response.headers), content=response.content, request=request)
        factory = Factory(httpx.MockTransport(transport))
        with TestClient(create_app(db, factory, clock)) as client:
            service = client.app.state.payments
            yield db, factory, service, client, clock

def customer(client, amount="1000", role="customer"):
    user = client.post("/accounts/register", json={"name":"Sara", "role":role}).json()["id"]
    if amount:
        assert client.post(f"/wallets/{user}/topup", json={"amount":amount}).status_code == 200
    return user

def pay(client, user, key="test-key", biller="electroco", amount="350", mode="success", agent=None):
    response = client.post("/payments", headers={"Idempotency-Key":key}, json={
        "user_id":user, "biller_id":biller, "account_number":"123456", "amount":amount,
        "mode":mode, "agent_id":agent})
    assert response.status_code == 200, response.text
    return response.json()

def bal(client, user):
    r = client.get(f"/wallets/{user}/balance").json()
    return r["available_piasters"], r["held_piasters"]

def test_01_duplicate_payment_is_one_charge(env):
    db, _, _, client, _ = env
    user = customer(client)
    first = pay(client, user)
    second = pay(client, user)
    assert first["reference"] == second["reference"]
    assert first["state"] == "Completed"
    assert bal(client, user) == (64750, 0)
    with db.transaction(False) as c:
        assert c.one("SELECT COUNT(*) AS n FROM payments")["n"] == 1
        assert c.one("SELECT COUNT(*) AS n FROM ledger_entries WHERE reason='payment_capture'")["n"] == 1

def test_02_timeout_is_unknown_and_held(env):
    _, _, _, client, _ = env
    user = customer(client)
    p = pay(client, user, mode="timeout")
    assert p["state"] == "Unknown"
    assert bal(client,user) == (64750,35250)

def test_03_aqua_refusal_releases_hold(env):
    db, _, svc, client, clock = env
    user = customer(client)
    p = pay(client,user,biller="aquaco",amount="225",mode="refuse")
    assert p["state"] == "Refunded"
    assert bal(client,user) == (100000,0)
    process_events(db,svc,clock)
    messages = client.get("/notifications", params={"reference":p["reference"]}).json()
    assert any(x["channel"] == "sms" and "A42" in x["message"] for x in messages)
    states = [x["state"] for x in client.get(f"/payments/{p['reference']}/history").json()]
    assert states == ["Initiated","FundsHeld","SentToBiller","Failed","Refunded"]

def test_04_concurrent_wallet_has_no_negative_balance(env):
    _, _, svc, client, _ = env
    user = customer(client, "400")
    def submit(key):
        return svc.pay(user,"electroco","123",35000,key)["state"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(submit, ["one","two"]))
    assert sorted(result) == ["Completed","Rejected"]
    assert bal(client,user) == (4750,0)

def test_05_sms_outage_does_not_reverse_payment(env):
    db, _, svc, client, clock = env
    user = customer(client)
    p = pay(client,user)
    for _ in range(4):
        process_events(db,svc,clock,lambda channel, message: channel != "sms")
        clock.at += 5
    messages = client.get("/notifications", params={"reference":p["reference"]}).json()
    sms = next(n for n in messages if n["channel"]=="sms")
    assert sms["attempts"] == 4 and sms["status"] == "undelivered"
    assert client.get(f"/payments/{p['reference']}").json()["state"] == "Completed"

def test_06_duplicate_callback_is_ignored(env):
    db, _, _, client, _ = env
    user = customer(client)
    p = pay(client,user,biller="topupnet",amount="100")
    assert p["state"] == "Unknown"
    data = {"reference":p["reference"],"status":"success"}
    for _ in range(2):
        response = client.post("/callbacks/topupnet",json=data,headers={"X-Callback-Secret":"local-callback-demo-key"})
        assert response.json()["state"] == "Completed"
    assert bal(client,user) == (89850,0)
    with db.transaction(False) as c:
        assert c.one("SELECT COUNT(*) AS n FROM ledger_entries WHERE reason='payment_capture'")["n"] == 1
        assert c.one("SELECT COUNT(*) AS n FROM audit_logs WHERE action='duplicate_result'")["n"] == 1

def test_07_reconciliation_detects_refunded_payment(env):
    db, _, svc, client, clock = env
    user = customer(client)
    p = pay(client,user,biller="aquaco",amount="225",mode="refuse")
    result = client.post("/reconciliation/import",json={"biller_id":"aquaco","csv_text":f"reference,amount,status\n{p['reference']},225.00,success"})
    assert result.json()["status"] == "queued"
    process_events(db,svc,clock)
    reports = client.get("/reconciliation/reports").json()
    assert reports[0]["reference"] == p["reference"]
    assert reports[0]["difference"] == "State mismatch"
    assert bal(client,user) == (100000,0)

def test_08_new_biller_registration_needs_no_payment_changes(env):
    _, factory, _, client, _ = env
    class NewAdapter:
        def __init__(self, **kwargs):
            pass
        def inquire(self, account, amount=None):
            return 10000
        def pay(self, reference, account, amount, mode):
            return Result("success")
        def status(self, reference):
            return Result("success")
    factory.register("newco", NewAdapter)
    new = {"id":"newco","name":"NewCo","adapter":"newco","service":"New utility","input_field":"account","fee":{"kind":"fixed","fixed":100}}
    assert client.post("/billers",json=new).status_code == 200
    user = customer(client)
    p = pay(client,user,biller="newco",amount="100")
    assert p["state"] == "Completed"

def test_fee_inquiry_promotion_commission_and_audit(env):
    db, _, _, client, clock = env
    user = customer(client)
    agent = customer(client, None, "agent")
    q = client.post("/bills/inquiry",json={"biller_id":"electroco","account_number":"123"}).json()
    assert q["total"] == "352.50"
    p = pay(client,user,agent=agent)
    assert p["fee"] == "2.50"
    assert bal(client,agent) == (100,0)
    assert client.patch("/billers/electroco/fee",json={"kind":"fixed","fixed":250,"promotion_start":clock.at-1,"promotion_end":clock.at+100}).status_code==200
    p = pay(client,user,key="promo")
    assert p["fee"] == "0.00"
    with db.transaction(False) as c:
        count = c.one("SELECT COUNT(*) AS n FROM ledger_entries")["n"]
        audited = c.one("SELECT COUNT(*) AS n FROM audit_logs WHERE action='money_movement'")["n"]
        assert count == audited

def test_account_velocity_block_and_verification(env):
    _, _, _, client, _ = env
    user = customer(client, "10000")
    for i in range(5):
        p = pay(client,user,key=str(i),biller="topupnet",amount="10")
        assert p["state"] == "Unknown"
    p = pay(client,user,key="six",biller="topupnet",amount="10")
    assert p["state"] == "Rejected" and "Velocity" in p["reason"]
    assert client.post(f"/accounts/{user}/unblock").status_code == 200
    assert client.post(f"/accounts/{user}/verify").json()["verification"]=="verified"

def test_retry_schedule_and_authoritative_settlement(env):
    db, _, svc, client, clock = env
    user = customer(client)
    p = pay(client,user,mode="timeout")
    ref = p["reference"]
    for offset in (60,300,900):
        clock.at = 1780000000 + offset
        svc.retry_due()
    with db.transaction(False) as c:
        row = get_payment(c,ref)
        assert row["state"] == "Unknown" and row["retry_count"]==3 and row["next_retry_at"] is None
    with db.transaction() as c:
        reconciliation.ingest(c,"electroco",[{"reference":ref,"amount":35000,"status":"success"}],clock())
    process_events(db,svc,clock)
    assert client.get(f"/payments/{ref}").json()["state"] == "Completed"

def test_resilience_and_catalog_admin(env):
    db, _, _, client, _ = env
    u = customer(client)
    pay(client,u,mode="timeout")
    assert pay(client,u,key="aqua-ok",biller="aquaco",amount="225")["state"]=="Completed"
    assert client.post("/billers/aquaco/disable").json()["active"]==0
    assert all(x["id"]!="aquaco" for x in client.get("/billers").json())
    with db.transaction(False) as c:
        assert len(c.all("SELECT * FROM audit_logs"))>0
        assert accounts.balance(c,u)["held"]==35250
        assert catalog.get_biller(c,"aquaco")["active"]==0

def test_idempotency_conflict_and_limits(env):
    _, _, _, client, _ = env
    u = customer(client,"20000")
    assert pay(client,u,amount="10001")["state"]=="Rejected"
    assert pay(client,u,key="big",biller="topupnet",amount="4900")["state"]=="Unknown"
    assert pay(client,u,key="daily",amount="350")["reason"]=="Daily limit exceeded"
    response = client.post("/payments",headers={"Idempotency-Key":"big"},json={"user_id":u,"biller_id":"topupnet","account_number":"123456","amount":"200"})
    assert response.status_code==400
