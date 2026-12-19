"""Capture actual frontend against real FastAPI in-process test transport.
No fabricated UI data; real API calls and database ledger. Works without TCP.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import httpx
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from app.db import Database
from app.integrations import Factory
from app.main import create_app
from mock_billers.server import app as mock_app

def main():
    os.environ["AQUA_DELAY"]="0"
    out=ROOT/"output"/"Preview"
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, TestClient(mock_app) as mock:
        def mock_transport(request):
            data=mock.request(request.method,request.url.path,content=request.content,headers=dict(request.headers))
            return httpx.Response(data.status_code,content=data.content,headers=dict(data.headers),request=request)
        db=Database(str(Path(temp)/"preview.db"))
        with TestClient(create_app(db,Factory(httpx.MockTransport(mock_transport)))) as client, sync_playwright() as pw:
            chrome=r"C:\Program Files\Google\Chrome\Application\chrome.exe"
            browser=pw.chromium.launch(executable_path=chrome,headless=True,args=["--no-sandbox","--disable-gpu"])
            page=browser.new_page(viewport={"width":1440,"height":1050},device_scale_factor=1)
            def fulfill(route):
                req=route.request
                path=req.url.split("localhost:8123",1)[1] if "localhost:8123" in req.url else None
                if path is None:
                    route.abort()
                    return
                response=client.request(req.method,path,content=req.post_data or "",headers={k:v for k,v in req.headers.items() if k.lower() not in {"host","content-length"}})
                route.fulfill(status=response.status_code,headers={k:v for k,v in response.headers.items() if k.lower() not in {"content-length","content-encoding"}},body=response.content)
            page.route("**/*",fulfill)
            page.goto("http://localhost:8123/")
            page.get_by_text("API online").wait_for()
            page.click("#register")
            page.get_by_text("New wallet created.").wait_for()
            page.click("#topup")
            page.get_by_text("Wallet top-up recorded.").wait_for()
            page.click("#inquiry")
            page.get_by_text("Bill inquiry successful.").wait_for()
            page.screenshot(path=str(out/"01_wallet_and_inquiry.png"),full_page=True)
            page.click("#pay")
            page.locator("#payment-notice").get_by_text("Completed:",exact=False).wait_for()
            page.screenshot(path=str(out/"02_successful_payment.png"),full_page=True)
            page.select_option("#biller","aquaco")
            page.click("#inquiry")
            page.get_by_text("Bill inquiry successful.").wait_for()
            page.select_option("#mode","refuse")
            page.click("#pay")
            page.locator("#payment-notice").get_by_text("Refunded:",exact=False).wait_for()
            page.screenshot(path=str(out/"03_failed_refunded.png"),full_page=True)
            page.select_option("#biller","topupnet")
            page.select_option("#mode","success")
            page.click("#inquiry")
            page.get_by_text("Bill inquiry successful.").wait_for()
            page.click("#pay")
            page.locator("#payment-notice").get_by_text("Unknown:",exact=False).wait_for()
            page.screenshot(path=str(out/"04_unknown_held.png"),full_page=True)
            page.click("#callback")
            page.wait_for_function("document.querySelector('#held').textContent === 'EGP 0.00'")
            page.click("#events")
            page.click("#notifs")
            page.wait_for_function("document.querySelector('#operation-result').textContent.includes('delivered')")
            page.screenshot(path=str(out/"05_callback_notifications.png"),full_page=True)
            browser.close()
            schema=client.get("/openapi.json").json()
            (out/"openapi.json").write_text(json.dumps(schema,indent=2),encoding="utf-8")
            print("Captured 5 live application screenshots via in-process FastAPI and mock adapters.")
            print("REST operations:",sum(len([method for method in methods if method in {"get","post","put","delete","patch"}]) for methods in schema["paths"].values()))
if __name__=="__main__":
    main()
