"""Exercise real HTTP API + mocks after launching run_local.py."""
import time
import uuid
import httpx

BASE = "http://127.0.0.1:8000"
def main():
    with httpx.Client(base_url=BASE, timeout=20) as client:
        def post(path, data=None, headers=None):
            response = client.post(path, json=data, headers=headers)
            response.raise_for_status()
            return response.json()
        u = post("/accounts/register", {"name":"Live Verification"})["id"]
        print("Customer:", u)
        print("Top-up:", post(f"/wallets/{u}/topup", {"amount":"1000"}))
        for biller, amount, mode in [("electroco","350","success"),("aquaco","225","refuse"),("topupnet","100","success")]:
            key = uuid.uuid4().hex
            inquiry = post("/bills/inquiry",{"biller_id":biller,"account_number":"123","amount":amount})
            p = post("/payments",{"user_id":u,"biller_id":biller,"account_number":"123","amount":amount,"mode":mode},{"Idempotency-Key":key})
            print(biller, inquiry["total"], p["state"], p["reference"])
            if biller == "electroco":
                assert p["state"] == "Completed"
            elif biller == "aquaco":
                assert p["state"] == "Refunded"
            else:
                assert p["state"] == "Unknown"
                for _ in range(15):
                    time.sleep(1)
                    status = client.get(f"/payments/{p['reference']}").json()["state"]
                    if status == "Completed":
                        break
                assert status == "Completed"
                print("TopUpNet callback:", status)
        print("Wallet:",client.get(f"/wallets/{u}/balance").json())
        print("Live HTTP smoke tests passed.")
if __name__ == "__main__":
    main()
