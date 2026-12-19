"""Payment orchestration: database locks, idempotency, state and ledger."""
from decimal import Decimal, ROUND_HALF_UP
import httpx
from app import accounts, catalog
from app.db import audit, emit, now, settings, uid
from app.fraud import FraudContext, check
from app.payment_state import State, TERMINAL, transition
from app.integrations.base import Result

def get_payment(c, reference, lock=False):
    payment = (c.lock if lock else c.one)("SELECT * FROM payments WHERE reference=?", (reference,))
    if not payment:
        raise LookupError("Payment not found")
    return payment

def change(c, p, target, reason, at):
    target = transition(p["state"], target)
    c.execute("UPDATE payments SET state=?, reason=?, updated_at=? WHERE reference=?", (target.value, reason, at, p["reference"]))
    c.execute("INSERT INTO payment_history VALUES (?,?,?,?,?)", (uid(), p["reference"], target.value, reason, at))
    p.update(state=target.value, reason=reason, updated_at=at)

def total(p):
    return p["amount"] + p["fee"]

class Payments:
    def __init__(self, db, factory, clock=now):
        self.db = db
        self.factory = factory
        self.clock = clock
    def inquiry(self, biller_id, account, requested_amount=None):
        with self.db.transaction(False) as c:
            b = catalog.get_biller(c, biller_id)
            if not b["active"] or not b["service_active"]:
                raise ValueError("Biller disabled")
            cfg = settings(c)
        adapter = self.factory.get(b["adapter"], cfg["biller_timeout"])
        amount = adapter.inquire(account, requested_amount)
        with self.db.transaction(False) as c:
            fee = catalog.fee(c, biller_id, amount, self.clock())
        return {"bill_amount": amount, "fee": fee, "total": amount + fee}
    def begin(self, user_id, biller_id, account, amount, idem_key, agent_id=None, mode="success"):
        at = self.clock()
        with self.db.transaction() as c:
            customer = accounts.require_user(c, user_id, lock=True)
            existing = c.one("SELECT * FROM payments WHERE user_id=? AND idem_key=?", (user_id, idem_key))
            if existing:
                if (existing["biller_id"], existing["account_number"], existing["amount"], existing["agent_id"]) != (biller_id, account, amount, agent_id):
                    raise ValueError("Idempotency key already used for different payment")
                return existing, None
            if amount <= 0:
                raise ValueError("Amount must be positive")
            b = catalog.get_biller(c, biller_id)
            if not b["active"] or not b["service_active"]:
                raise ValueError("Biller disabled")
            if agent_id:
                agent = accounts.require_user(c, agent_id)
                if agent["role"] != "agent":
                    raise ValueError("Agent account required")
            cfg = settings(c)
            fee = catalog.fee(c, biller_id, amount, at)
            ref = "PL-" + uid()[:16].upper()
            p = {"reference": ref, "user_id": user_id, "biller_id": biller_id, "agent_id": agent_id,
                 "account_number": account, "amount": amount, "fee": fee, "idem_key": idem_key,
                 "state": State.INITIATED.value, "reason": "", "mock_mode": mode, "created_at": at, "updated_at": at,
                 "retry_count": 0, "next_retry_at": None, "unknown_since": None}
            c.execute("INSERT INTO payments(reference,user_id,biller_id,agent_id,account_number,amount,fee,idem_key,state,reason,mock_mode,created_at,updated_at,retry_count,next_retry_at,unknown_since) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      tuple(p.values()))
            c.execute("INSERT INTO payment_history VALUES (?,?,?,?,?)", (uid(), ref, State.INITIATED.value, "Request received", at))
            used = c.one("SELECT COALESCE(SUM(amount),0) AS total FROM payments WHERE user_id=? AND created_at>=? AND state IN ('FundsHeld','SentToBiller','Unknown','Completed')",
                         (user_id, at - at % 86400))["total"]
            attempts = c.one("SELECT COUNT(*) AS n FROM payments WHERE user_id=? AND created_at>=? AND reference<>?",
                             (user_id, at - cfg["velocity_period"], ref))["n"]
            daily_limit = cfg["verified_limit"] if customer["verification"] == "verified" else cfg["basic_limit"]
            context = FraudContext(amount, accounts.balance(c, user_id)["available"], amount + fee,
                                   int(used), daily_limit, cfg["min_amount"], cfg["max_amount"],
                                   int(attempts), cfg["velocity_limit"], bool(customer["manual_block"] or customer["blocked_until"] > at))
            reason = check(context)
            if reason:
                if reason == "Velocity limit exceeded":
                    c.execute("UPDATE users SET blocked_until=? WHERE id=?", (at + cfg["block_seconds"], user_id))
                    audit(c, "fraud", "velocity_block", user_id, reason, at)
                change(c, p, State.REJECTED, reason, at)
                return p, None
            accounts.movement(c, user_id, -(amount + fee), amount + fee, "payment_hold", ref, user_id, at)
            change(c, p, State.FUNDS_HELD, "Funds reserved", at)
            change(c, p, State.SENT, "Sending to biller", at)
            return p, (b["adapter"], cfg["biller_timeout"])
    def pay(self, user_id, biller_id, account, amount, idem_key, agent_id=None, mode="success"):
        p, target = self.begin(user_id, biller_id, account, amount, idem_key, agent_id, mode)
        if not target:
            return p
        try:
            adapter = self.factory.get(*target)
            result = adapter.pay(p["reference"], account, amount, mode)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            result = Result("pending", f"Biller not confirmed: {type(exc).__name__}")
        return self.resolve(p["reference"], result.status, result.reason)
    def resolve(self, reference, outcome, reason="", callback=False):
        if outcome not in {"success", "failed", "pending"}:
            raise ValueError("Invalid payment outcome")
        at = self.clock()
        with self.db.transaction() as c:
            p = get_payment(c, reference, lock=True)
            if callback and p["biller_id"] != "topupnet":
                raise ValueError("Callback does not match biller")
            if State(p["state"]) in TERMINAL:
                audit(c, "biller", "duplicate_result", reference, f"Ignored {outcome}", at)
                return p
            if State(p["state"]) not in {State.SENT, State.UNKNOWN}:
                raise ValueError("Payment not awaiting biller")
            if outcome == "pending":
                if p["state"] == State.SENT.value:
                    change(c, p, State.UNKNOWN, reason or "Payment processing", at)
                    delay = settings(c)["retry_delays"][0]
                    c.execute("UPDATE payments SET unknown_since=?, next_retry_at=? WHERE reference=?", (at, at + delay, reference))
                return get_payment(c, reference)
            if outcome == "success":
                # Lock all affected wallets in stable order before posting movements.
                for wallet in sorted({p["user_id"], "__paylink__"} | ({p["agent_id"]} if p["agent_id"] else set())):
                    accounts.require_user(c, wallet, lock=True)
                accounts.movement(c, p["user_id"], 0, -total(p), "payment_capture", reference, at=at)
                if p["fee"]:
                    accounts.movement(c, "__paylink__", p["fee"], 0, "service_fee_income", reference, at=at)
                if p["agent_id"] and p["fee"]:
                    rate = Decimal(settings(c)["agent_commission_rate"])
                    commission = int((Decimal(p["fee"]) * rate / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                    if commission:
                        accounts.movement(c, "__paylink__", -commission, 0, "agent_commission_expense", reference, at=at)
                        accounts.movement(c, p["agent_id"], commission, 0, "agent_commission", reference, at=at)
                    c.execute("INSERT INTO commissions VALUES (?,?,?,?)", (reference, p["agent_id"], commission, at))
                change(c, p, State.COMPLETED, reason or "Confirmed by biller", at)
                emit(c, "PaymentCompleted", {"reference": reference, "reason": p["reason"]}, at)
            else:
                change(c, p, State.FAILED, reason or "Biller refused", at)
                accounts.movement(c, p["user_id"], total(p), -total(p), "payment_refund", reference, at=at)
                change(c, p, State.REFUNDED, reason or "Hold released", at)
                emit(c, "PaymentRefunded", {"reference": reference, "reason": p["reason"]}, at)
            c.execute("UPDATE payments SET next_retry_at=NULL WHERE reference=?", (reference,))
            return get_payment(c, reference)
    def retry_due(self):
        at = self.clock()
        with self.db.transaction(False) as c:
            cfg = settings(c)
            stranded = c.all("SELECT reference FROM payments WHERE state='SentToBiller' AND updated_at<=?", (at - cfg["biller_timeout"],))
            candidates = c.all("SELECT reference FROM payments WHERE state='Unknown' AND next_retry_at<=?", (at,))
        for row in stranded:
            self.resolve(row["reference"], "pending", "No final response")
        for row in candidates:
            ref = row["reference"]
            with self.db.transaction() as c:
                p = get_payment(c, ref, lock=True)
                if p["state"] != State.UNKNOWN.value or p["next_retry_at"] is None or p["next_retry_at"] > at:
                    continue
                delays = settings(c)["retry_delays"]
                count = p["retry_count"] + 1
                next_at = p["unknown_since"] + delays[count] if count < len(delays) else None
                c.execute("UPDATE payments SET retry_count=?, next_retry_at=? WHERE reference=?", (count, next_at, ref))
                adapter_key = catalog.get_biller(c, p["biller_id"])["adapter"]
                audit(c, "retry_worker", "query_biller", ref, f"Attempt {count}", at)
            try:
                result = self.factory.get(adapter_key, cfg["biller_timeout"]).status(ref)
            except (httpx.HTTPError, ValueError, KeyError):
                continue
            self.resolve(ref, result.status, result.reason)

def history(c, reference):
    get_payment(c, reference)
    return c.all("SELECT state,reason,created_at FROM payment_history WHERE payment_ref=? ORDER BY created_at, CASE state WHEN 'Initiated' THEN 0 WHEN 'FundsHeld' THEN 1 WHEN 'SentToBiller' THEN 2 WHEN 'Unknown' THEN 3 WHEN 'Failed' THEN 4 WHEN 'Completed' THEN 5 WHEN 'Rejected' THEN 5 WHEN 'Refunded' THEN 6 END", (reference,))

def public(p):
    return {**p, "total": total(p)}
