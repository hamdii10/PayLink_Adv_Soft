"""Biller catalog and persisted fee configuration."""
import json
from app.db import audit, now, settings
from app.fees import strategy

def list_billers(c, include_disabled=False):
    return c.all("SELECT b.*, s.name AS service, s.input_field, s.min_amount, s.max_amount FROM billers b JOIN services s ON b.id=s.biller_id" +
                 ("" if include_disabled else " WHERE b.active=1 AND s.active=1") + " ORDER BY b.name")

def get_biller(c, biller_id):
    b = c.one("SELECT b.*, s.name AS service, s.input_field, s.min_amount, s.max_amount, s.active AS service_active FROM billers b JOIN services s ON b.id=s.biller_id WHERE b.id=?", (biller_id,))
    if not b:
        raise LookupError("Biller not found")
    return b

def fee(c, biller_id, amount, at=None):
    row = c.one("SELECT rule FROM fee_rules WHERE biller_id=?", (biller_id,))
    if not row:
        raise LookupError("Fee rule not found")
    return strategy(json.loads(row["rule"]), at or now()).calculate(amount)

def set_biller(c, b, creating=False):
    if creating:
        c.execute("INSERT INTO billers VALUES (?,?,?,?)", (b["id"], b["name"], b["adapter"], int(b["active"])))
        cfg = settings(c)
        c.execute("INSERT INTO services VALUES (?,?,?,?,?,?,?)", (b["id"], b["id"], b["service"], b["input_field"], cfg["min_amount"], cfg["max_amount"], int(b["active"])))
        c.execute("INSERT INTO fee_rules VALUES (?,?)", (b["id"], json.dumps(b["fee"])))
    else:
        get_biller(c, b["id"])
        c.execute("UPDATE billers SET name=?, adapter=?, active=? WHERE id=?", (b["name"], b["adapter"], int(b["active"]), b["id"]))
        c.execute("UPDATE services SET name=?, input_field=?, active=? WHERE id=?", (b["service"], b["input_field"], int(b["active"]), b["id"]))
    audit(c, "admin", "add_biller" if creating else "edit_biller", b["id"], b["name"])
    return get_biller(c, b["id"])

def disable(c, biller_id):
    get_biller(c, biller_id)
    c.execute("UPDATE billers SET active=0 WHERE id=?", (biller_id,))
    c.execute("UPDATE services SET active=0 WHERE biller_id=?", (biller_id,))
    audit(c, "admin", "disable_biller", biller_id, "Disabled")
    return get_biller(c, biller_id)
