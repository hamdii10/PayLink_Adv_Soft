"""Asynchronous subscriber and notification delivery with three retries."""
from app.db import uid, settings

def enqueue(c, payload, event_type, at):
    ref = payload["reference"]
    message = f"{ref}: " + ("Payment completed." if event_type == "PaymentCompleted" else "Payment failed; held money returned.") + " " + payload.get("reason", "")
    for channel in ("sms", "push", "email"):
        c.execute("INSERT INTO notifications VALUES (?,?,?,?,?,?,?) ON CONFLICT(payment_ref,channel) DO NOTHING",
                  (uid(), ref, channel, message, "pending", 0, at))

def deliver_due(db, at, sender):
    with db.transaction() as c:
        cfg = settings(c)
        due = c.all("SELECT id FROM notifications WHERE status='pending' AND next_attempt<=?", (at,))
        for row in due:
            n = c.lock("SELECT * FROM notifications WHERE id=?", (row["id"],))
            if n["status"] != "pending" or n["next_attempt"] > at:
                continue
            attempts = n["attempts"] + 1
            try:
                success = sender(n["channel"], n["message"])
            except Exception:
                success = False
            status = "delivered" if success else ("undelivered" if attempts >= 1 + cfg["notification_retries"] else "pending")
            c.execute("UPDATE notifications SET status=?, attempts=?, next_attempt=? WHERE id=?",
                      (status, attempts, at + cfg["notification_retry_delay"], n["id"]))
