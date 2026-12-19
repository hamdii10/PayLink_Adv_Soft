"""Reconciliation subscriber compares local records with a settlement-file batch."""
from app.db import uid, audit
from hashlib import sha256
from app.payments import get_payment

def ingest(c, biller_id, rows, at, complete=False):
    from app.db import emit
    ids = []
    for row in rows:
        record_id = uid()
        c.execute("INSERT INTO settlement_records VALUES (?,?,?,?,?,?)",
                  (record_id, biller_id, row["reference"], row["amount"], row["status"], at))
        ids.append(record_id)
    emit(c, "SettlementImported", {"biller_id": biller_id, "ids": ids, "complete": complete}, at)
    audit(c, "support", "import_settlement", biller_id, f"{len(rows)} records", at)

def compare(c, payload, at):
    biller_id = payload["biller_id"]
    known = set()
    outcomes = []
    for ident in payload["ids"]:
        remote = c.one("SELECT * FROM settlement_records WHERE id=?", (ident,))
        reference = remote["reference"]
        known.add(reference)
        p = c.one("SELECT * FROM payments WHERE reference=? AND biller_id=?", (reference, biller_id))
        local = p["state"] if p else "Missing"
        remote_state = remote["status"]
        difference = None
        if not p:
            difference = "Missing local payment"
        elif remote["amount"] != p["amount"]:
            difference = "Amount mismatch"
        elif p["state"] == "Unknown" and remote_state in {"success", "failed"}:
            outcomes.append((reference, remote_state, "Confirmed by settlement"))
        elif (local == "Completed" and remote_state != "success") or (local in {"Failed", "Refunded", "Rejected"} and remote_state == "success"):
            difference = "State mismatch"
        if difference:
            c.execute("INSERT INTO reconciliation_reports VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                      (sha256((ident+":"+difference).encode()).hexdigest(), biller_id, reference, local, remote_state, difference, at))
    if payload.get("complete"):
        day_start = at - at % 86400
        for p in c.all("SELECT * FROM payments WHERE biller_id=? AND created_at>=? AND state IN ('Completed','Unknown')", (biller_id, day_start)):
            if p["reference"] not in known:
                if p["state"] == "Unknown":
                    outcomes.append((p["reference"], "failed", "Absent from authoritative full-day settlement"))
                else:
                    c.execute("INSERT INTO reconciliation_reports VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                              (sha256((biller_id+p["reference"]+str(day_start)).encode()).hexdigest(), biller_id, p["reference"], p["state"], "Missing", "Missing from complete settlement", at))
    return outcomes

def search(c, reference):
    p = get_payment(c, reference)
    return c.all("SELECT * FROM reconciliation_reports WHERE reference=?", (p["reference"],))
