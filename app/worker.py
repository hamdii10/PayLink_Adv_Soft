import os
import time
from app.db import Database
from app.events import process_events
from app.integrations import Factory
from app.payments import Payments

def main():
    db = Database()
    payments = Payments(db, Factory())
    while True:
        try:
            payments.retry_due()
            process_events(db, payments)
        except Exception as exc:
            print(f"Worker retry: {type(exc).__name__}: {exc}", flush=True)
        time.sleep(float(os.getenv("WORKER_INTERVAL", "2")))

if __name__ == "__main__":
    main()
