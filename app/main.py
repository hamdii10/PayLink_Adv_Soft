"""PayLink REST interface. This educational simulator uses explicit account IDs."""
from contextlib import asynccontextmanager
import csv
import io
import json
import os
from decimal import Decimal
from pathlib import Path
import hmac
import httpx
from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Literal
from app import accounts, catalog, reconciliation
from app.db import Database, audit, now, settings
from app.events import process_events
from app.fees import cents, egp, strategy
from app.integrations import Factory
from app.payments import Payments, get_payment, history, public

class AccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    role: Literal["customer", "agent", "admin", "support"] = "customer"

class TopupIn(BaseModel):
    amount: Decimal = Field(gt=0, le=1000000)

class InquiryIn(BaseModel):
    biller_id: str
    account_number: str = Field(min_length=1, max_length=80)
    amount: Decimal | None = Field(None, gt=0, le=1000000)

class PaymentIn(InquiryIn):
    user_id: str
    amount: Decimal = Field(gt=0, le=1000000)
    agent_id: str | None = None
    mode: Literal["success", "refuse", "timeout"] = "success"

class CallbackIn(BaseModel):
    reference: str
    status: Literal["success", "failed"]
    reason: str = ""

class BillerIn(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,30}$")
    name: str = Field(min_length=1)
    adapter: str
    service: str
    input_field: str
    active: bool = True
    fee: dict = Field(default_factory=lambda: {"kind": "fixed", "fixed": 250})

class SettlementIn(BaseModel):
    biller_id: str
    csv_text: str
    complete: bool = False

def view_balance(b):
    return {**{k + "_piasters": v for k, v in b.items()}, **{k: egp(v) for k, v in b.items()}}

def monetary_view(data, fields):
    out = dict(data)
    for k in fields:
        out[k + "_piasters"] = int(out[k])
        out[k] = egp(out[k])
    return out

def validate_fee(rule):
    kind = rule.get("kind")
    fields = {"fixed": ["fixed"], "percentage": ["minimum"], "tiered": ["threshold", "low", "high"]}.get(kind)
    if fields is None:
        raise ValueError("Unsupported fee strategy")
    for field in fields:
        if type(rule.get(field)) is not int or rule[field] < 0:
            raise ValueError(f"{field} must be a nonnegative integer (piasters)")
    if kind == "percentage":
        rate = Decimal(str(rule.get("rate")))
        if not rate.is_finite() or not 0 <= rate <= 100:
            raise ValueError("Rate must be between 0 and 100")
    if rule.get("promotion_start") is not None and (type(rule["promotion_start"]) is not int or
             type(rule.get("promotion_end")) is not int or rule["promotion_end"] < rule["promotion_start"]):
        raise ValueError("Invalid promotion interval")
    strategy(rule, now()).calculate(10000)

def create_app(db=None, factory=None, clock=now):
    db = db or Database()
    factory = factory or Factory()
    pay = Payments(db, factory, clock)
    @asynccontextmanager
    async def lifespan(_app):
        db.initialize()
        try:
            yield
        finally:
            factory.close()
    app = FastAPI(title="PayLink API", version="2.0.0", description="Educational wallet and bill payment simulator. Amount inputs in EGP.", lifespan=lifespan)
    app.state.db = db
    app.state.payments = pay
    @app.exception_handler(ValueError)
    async def bad_request(_request: Request, exc: ValueError):
        return JSONResponse(status_code=400, content={"detail": str(exc)})
    @app.exception_handler(LookupError)
    async def not_found(_request: Request, exc: LookupError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})
    @app.exception_handler(httpx.HTTPError)
    async def biller_error(_request: Request, _exc: httpx.HTTPError):
        return JSONResponse(status_code=502, content={"detail": "Biller unavailable"})
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard():
        return (Path(__file__).resolve().parent.parent / "frontend/index.html").read_text(encoding="utf-8")
    @app.get("/health", tags=["System"])
    def health():
        with db.transaction(False) as c:
            c.one("SELECT 1 AS ok")
        return {"status": "ok", "database": "postgresql" if db.postgres else "sqlite"}
    @app.post("/accounts/register", tags=["Accounts"])
    def register(body: AccountIn):
        with db.transaction() as c:
            return accounts.register(c, body.name, body.role)
    @app.get("/accounts", tags=["Accounts"])
    def list_accounts():
        with db.transaction(False) as c:
            return c.all("SELECT * FROM users WHERE role<>'system' ORDER BY created_at")
    @app.get("/accounts/{user_id}", tags=["Accounts"])
    def account(user_id: str):
        with db.transaction(False) as c:
            return accounts.require_user(c, user_id)
    @app.post("/accounts/{user_id}/verify", tags=["Accounts"])
    def verify(user_id: str):
        with db.transaction() as c:
            return accounts.set_verification(c, user_id)
    @app.post("/accounts/{user_id}/block", tags=["Accounts"])
    def block(user_id: str):
        with db.transaction() as c:
            return accounts.set_block(c, user_id, True)
    @app.post("/accounts/{user_id}/unblock", tags=["Accounts"])
    def unblock(user_id: str):
        with db.transaction() as c:
            return accounts.set_block(c, user_id, False)
    @app.get("/wallets/{user_id}/balance", tags=["Wallet"])
    def wallet(user_id: str):
        with db.transaction(False) as c:
            return view_balance(accounts.balance(c, user_id))
    @app.post("/wallets/{user_id}/topup", tags=["Wallet"])
    def topup(user_id: str, body: TopupIn):
        with db.transaction() as c:
            return view_balance(accounts.topup(c, user_id, cents(body.amount)))
    @app.get("/wallets/{user_id}/transactions", tags=["Wallet"])
    def ledger(user_id: str):
        with db.transaction(False) as c:
            accounts.require_user(c, user_id)
            return [monetary_view(r, ("available_delta", "held_delta")) for r in c.all("SELECT * FROM ledger_entries WHERE wallet_id=? ORDER BY created_at", (user_id,))]
    @app.get("/billers", tags=["Catalog"])
    def billers(include_disabled: bool = False):
        with db.transaction(False) as c:
            return catalog.list_billers(c, include_disabled)
    @app.get("/billers/{biller_id}", tags=["Catalog"])
    def biller(biller_id: str):
        with db.transaction(False) as c:
            return catalog.get_biller(c, biller_id)
    @app.get("/billers/{biller_id}/services", tags=["Catalog"])
    def services(biller_id: str):
        with db.transaction(False) as c:
            catalog.get_biller(c, biller_id)
            return c.all("SELECT * FROM services WHERE biller_id=?", (biller_id,))
    @app.post("/billers", tags=["Catalog"])
    def add_biller(body: BillerIn):
        validate_fee(body.fee)
        factory.get(body.adapter)
        with db.transaction() as c:
            if c.one("SELECT id FROM billers WHERE id=?", (body.id,)):
                raise ValueError("Biller already exists")
            return catalog.set_biller(c, body.model_dump(), True)
    @app.patch("/billers/{biller_id}", tags=["Catalog"])
    def edit_biller(biller_id: str, body: BillerIn):
        if biller_id != body.id:
            raise ValueError("Biller ID cannot be changed")
        factory.get(body.adapter)
        with db.transaction() as c:
            return catalog.set_biller(c, body.model_dump())
    @app.post("/billers/{biller_id}/disable", tags=["Catalog"])
    def disable(biller_id: str):
        with db.transaction() as c:
            return catalog.disable(c, biller_id)
    @app.patch("/billers/{biller_id}/fee", tags=["Fees"])
    def change_fee(biller_id: str, rule: dict):
        validate_fee(rule)
        with db.transaction() as c:
            catalog.get_biller(c, biller_id)
            c.execute("UPDATE fee_rules SET rule=? WHERE biller_id=?", (json.dumps(rule), biller_id))
            audit(c, "admin", "fee_rule_update", biller_id, json.dumps(rule))
        return rule
    @app.get("/settings", tags=["Admin"])
    def get_settings():
        with db.transaction(False) as c:
            return settings(c)
    @app.patch("/settings/{key}", tags=["Admin"])
    def update_setting(key: str, body: dict):
        value = body.get("value")
        allowed = {"basic_limit", "verified_limit", "min_amount", "max_amount", "velocity_limit", "block_seconds"}
        if key not in allowed or type(value) is not int or value <= 0:
            raise ValueError("Unsupported setting or invalid value")
        with db.transaction() as c:
            c.execute("UPDATE system_settings SET value=? WHERE key=?", (json.dumps(value), key))
            audit(c, "admin", "setting_update", key, str(value))
        return {key: value}
    @app.post("/bills/inquiry", tags=["Payments"])
    def inquiry(body: InquiryIn):
        result = pay.inquiry(body.biller_id, body.account_number, cents(body.amount) if body.amount else None)
        return monetary_view(result, ("bill_amount", "fee", "total"))
    @app.post("/payments", tags=["Payments"])
    def new_payment(body: PaymentIn, idempotency_key: str = Header(..., min_length=1, max_length=128)):
        p = pay.pay(body.user_id, body.biller_id, body.account_number, cents(body.amount), idempotency_key, body.agent_id, body.mode)
        return monetary_view(public(p), ("amount", "fee", "total"))
    @app.get("/payments", tags=["Payments"])
    def list_payments(user_id: str | None = None):
        with db.transaction(False) as c:
            rows = c.all("SELECT * FROM payments WHERE user_id=? ORDER BY created_at DESC", (user_id,)) if user_id else c.all("SELECT * FROM payments ORDER BY created_at DESC")
            return [monetary_view(public(p), ("amount", "fee", "total")) for p in rows]
    @app.get("/payments/{reference}", tags=["Payments"])
    def payment(reference: str):
        with db.transaction(False) as c:
            return monetary_view(public(get_payment(c, reference)), ("amount", "fee", "total"))
    @app.get("/payments/{reference}/history", tags=["Payments"])
    def payment_history(reference: str):
        with db.transaction(False) as c:
            return history(c, reference)
    @app.post("/callbacks/topupnet", tags=["Integration"])
    def callback(body: CallbackIn, x_callback_secret: str = Header("")):
        secret = os.getenv("CALLBACK_SECRET", "local-callback-demo-key")
        if not hmac.compare_digest(x_callback_secret, secret):
            return JSONResponse(status_code=401, content={"detail":"Invalid callback secret"})
        p = pay.resolve(body.reference, body.status, body.reason, callback=True)
        return monetary_view(public(p), ("amount", "fee", "total"))
    @app.get("/notifications", tags=["Notifications"])
    def notifications(reference: str | None = None):
        with db.transaction(False) as c:
            return c.all("SELECT * FROM notifications WHERE payment_ref=?", (reference,)) if reference else c.all("SELECT * FROM notifications ORDER BY next_attempt DESC")
    @app.post("/reconciliation/import", tags=["Reconciliation"])
    def import_settlement(body: SettlementIn):
        reader = csv.DictReader(io.StringIO(body.csv_text))
        if not reader.fieldnames or not {"reference", "amount", "status"}.issubset(reader.fieldnames):
            raise ValueError("CSV needs reference,amount,status")
        rows = []
        for row in reader:
            if row["status"] not in {"success", "failed"}:
                raise ValueError("Invalid settlement status")
            rows.append({"reference": row["reference"], "amount": cents(row["amount"]), "status": row["status"]})
        with db.transaction() as c:
            catalog.get_biller(c, body.biller_id)
            reconciliation.ingest(c, body.biller_id, rows, clock(), body.complete)
        return {"status": "queued", "records": len(rows)}
    @app.get("/reconciliation/reports", tags=["Reconciliation"])
    def reports():
        with db.transaction(False) as c:
            return c.all("SELECT * FROM reconciliation_reports ORDER BY created_at DESC")
    @app.post("/system/process-events", tags=["System"])
    def run_worker():
        pay.retry_due()
        process_events(db, pay, clock)
        return {"status": "processed"}
    @app.get("/audit-logs", tags=["Audit"])
    def logs(limit: int = Query(100, ge=1, le=1000)):
        with db.transaction(False) as c:
            return c.all("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,))
    @app.get("/reports/daily", tags=["Audit"])
    def daily():
        at = clock()
        with db.transaction(False) as c:
            rows = c.all("SELECT biller_id,state,COUNT(*) AS count,COALESCE(SUM(amount),0) AS amount,COALESCE(SUM(fee),0) AS fees FROM payments WHERE created_at>=? GROUP BY biller_id,state", (at-at%86400,))
            commissions = c.one("SELECT COALESCE(SUM(amount),0) AS total FROM commissions WHERE created_at>=?", (at-at%86400,))
            return {"payments": [monetary_view(r, ("amount","fees")) for r in rows], "commissions": egp(commissions["total"])}
    return app

app = create_app()
