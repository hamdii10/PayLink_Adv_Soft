"""Wallet service: balances are derived from immutable ledger entries."""
from app.db import audit, now, uid

def require_user(c, user_id, lock=False):
    user = (c.lock if lock else c.one)("SELECT * FROM users WHERE id=?", (user_id,))
    if not user:
        raise LookupError("Account not found")
    return user

def register(c, name, role="customer"):
    if role not in {"customer", "agent", "admin", "support"}:
        raise ValueError("Invalid role")
    user_id = uid()
    c.execute("INSERT INTO users(id,name,role,created_at) VALUES (?,?,?,?)", (user_id, name, role, now()))
    c.execute("INSERT INTO wallets VALUES (?,?)", (user_id, now()))
    audit(c, user_id, "register", user_id, role)
    return require_user(c, user_id)

def balance(c, user_id):
    require_user(c, user_id)
    row = c.one("SELECT COALESCE(SUM(available_delta),0) AS available, COALESCE(SUM(held_delta),0) AS held FROM ledger_entries WHERE wallet_id=?", (user_id,))
    return {k: int(v) for k, v in row.items()}

def movement(c, wallet_id, available, held, reason, payment_ref=None, actor="system", at=None):
    require_user(c, wallet_id, lock=True)
    totals = balance(c, wallet_id)
    if totals["available"] + available < 0 or totals["held"] + held < 0:
        raise ValueError("Insufficient wallet balance")
    entry = uid()
    timestamp = at or now()
    c.execute("INSERT INTO ledger_entries VALUES (?,?,?,?,?,?,?,?)",
              (entry, wallet_id, payment_ref, available, held, reason, actor, timestamp))
    audit(c, actor, "money_movement", entry, reason, timestamp)
    return entry

def topup(c, user_id, amount):
    if amount <= 0:
        raise ValueError("Top-up must be positive")
    movement(c, user_id, amount, 0, "wallet_topup", actor=user_id)
    return balance(c, user_id)

def set_verification(c, user_id):
    require_user(c, user_id, lock=True)
    c.execute("UPDATE users SET verification='verified' WHERE id=?", (user_id,))
    audit(c, "admin", "verify", user_id, "Verified account")
    return require_user(c, user_id)

def set_block(c, user_id, blocked):
    require_user(c, user_id, lock=True)
    c.execute("UPDATE users SET manual_block=?, blocked_until=0 WHERE id=?", (int(blocked), user_id))
    audit(c, "support", "block" if blocked else "unblock", user_id, "Manual action")
    return require_user(c, user_id)
