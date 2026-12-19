"""60-second sustained live HTTP benchmark; use an isolated demonstration DB."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import time
import uuid
import httpx
from app.accounts import register, topup
from app.db import Database
import os
BASE = os.getenv("BENCHMARK_BASE_URL", "http://127.0.0.1:8000")

def main():
    db = Database()
    ids = []
    with db.transaction() as c:
        for n in range(1600):
            user = register(c, f"Benchmark {n:04d}")["id"]
            topup(c,user,200000)
            ids.append(user)
    start = time.monotonic()
    duration = 60
    def run(worker):
        counter = Counter()
        with httpx.Client(base_url=BASE, timeout=20) as client:
            idx = worker
            while time.monotonic() - start < duration:
                customer = ids[(idx // 5) % len(ids)]
                idx += 16
                try:
                    r = client.post("/payments",json={"user_id":customer,"biller_id":"electroco","account_number":"123","amount":"350"},
                                    headers={"Idempotency-Key":uuid.uuid4().hex})
                    counter[r.json().get("state","http_error")] += 1
                except Exception:
                    counter["error"] += 1
        return counter
    counts = Counter()
    with ThreadPoolExecutor(max_workers=16) as pool:
        for result in pool.map(run, range(16)):
            counts.update(result)
    elapsed = time.monotonic()-start
    print("Elapsed seconds:", round(elapsed,2))
    print("Results:", dict(counts))
    print("Completed payments/sec:", round(counts["Completed"]/elapsed,2))
    print("Target:", "PASS" if counts["Completed"]/elapsed>=100 else "NOT MET")
if __name__ == "__main__":
    main()
