"""Start the API, all three mock ports and a worker on one computer."""
import os
import subprocess
import sys
import time
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parent
def run(*args):
    return subprocess.Popen([sys.executable, *args], cwd=ROOT, env=os.environ.copy())

def main():
    os.environ.setdefault("MOCK_CALLBACK_DELAY", "10")
    os.environ.setdefault("AQUA_DELAY", "2")
    processes = []
    try:
        for port in (9001, 9002, 9003):
            processes.append(run("-m", "uvicorn", "mock_billers.server:app", "--port", str(port)))
        processes.append(run("-m", "uvicorn", "app.main:app", "--port", "8000"))
        for _ in range(40):
            try:
                if httpx.get("http://127.0.0.1:8000/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError("API failed to start")
        processes.append(run("-m", "app.worker"))
        print("PayLink available at http://127.0.0.1:8000", flush=True)
        while all(p.poll() is None for p in processes):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
        for p in processes:
            p.wait()

if __name__ == "__main__":
    main()
