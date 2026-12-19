"""Single-process-tree HTTP verification (launch independent mock/API children)."""
import os
import sys
import time
import subprocess
import uuid
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from scripts import benchmark, smoke_live

def start(port, app, env):
    return subprocess.Popen([sys.executable,"-m","uvicorn",app,"--port",str(port),"--log-level","warning"],cwd=ROOT,env=env)
def main():
    env=os.environ.copy()
    env.update(ELECTROCO_URL="http://127.0.0.1:9101",AQUACO_URL="http://127.0.0.1:9102",
               TOPUPNET_URL="http://127.0.0.1:9103",PAYLINK_CALLBACK_URL="http://127.0.0.1:8100/callbacks/topupnet",
               MOCK_CALLBACK_DELAY="3",AQUA_DELAY="2",DATABASE_URL=str(ROOT/(f"live-verified-{uuid.uuid4().hex[:8]}.db")))
    os.environ.update(env)
    children=[]
    try:
        for port in (9101,9102,9103):
            children.append(start(port,"mock_billers.server:app",env))
        children.append(start(8100,"app.main:app",env))
        for _ in range(40):
            try:
                for port in (8100,9101,9102,9103):
                    httpx.get(f"http://127.0.0.1:{port}/health",timeout=1).raise_for_status()
                break
            except httpx.HTTPError:
                time.sleep(.5)
        else:
            raise RuntimeError("Cannot connect to local servers")
        print("All 4 independent HTTP services healthy",flush=True)
        smoke_live.BASE="http://127.0.0.1:8100"
        smoke_live.main()
        print("Starting isolated benchmark",flush=True)
        benchmark.BASE=smoke_live.BASE
        benchmark.main()
    finally:
        for p in children:
            p.terminate()
        for p in children:
            p.wait()
if __name__=="__main__":
    main()
