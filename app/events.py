"""Durable DB event bus: observer handlers run separately from payment execution."""
import json
import os
from app import notifications, reconciliation
from app.db import now

def mock_sender(channel, message):
    if channel == "sms" and os.getenv("SIMULATE_SMS_DOWN", "0") == "1":
        return False
    return True

def process_events(db, payments, clock=now, sender=mock_sender):
    at = clock()
    # Claim one event at a time under lock. Reconciliation outcome application is
    # idempotent; if the process dies before marking, the event can be replayed.
    with db.transaction(False) as c:
        ids = [r["id"] for r in c.all("SELECT id FROM events WHERE processed_at IS NULL ORDER BY created_at,id")]
    for ident in ids:
        outcomes = []
        with db.transaction() as c:
            event = c.lock("SELECT * FROM events WHERE id=?", (ident,))
            if not event or event["processed_at"] is not None:
                continue
            payload = json.loads(event["payload"])
            if event["event_type"] in {"PaymentCompleted", "PaymentRefunded"}:
                notifications.enqueue(c, payload, event["event_type"], at)
            elif event["event_type"] == "SettlementImported":
                outcomes = reconciliation.compare(c, payload, at)
        for ref, outcome, reason in outcomes:
            payments.resolve(ref, outcome, reason)
        with db.transaction() as c:
            c.execute("UPDATE events SET processed_at=? WHERE id=? AND processed_at IS NULL", (at, ident))
    notifications.deliver_due(db, at, sender)
