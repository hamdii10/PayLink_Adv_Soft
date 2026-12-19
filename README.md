# PayLink â€” Advanced Software Engineering Project
Academic simulation by Ahmed Hamdy Kamal Eldeen and Hana Alaaeldin Abbas Fawzy Saleh (Masters Students).

## Run with Docker (target: PostgreSQL)
```shell
docker compose up --build -d --wait
```
Open http://localhost:8000; Swagger API at http://localhost:8000/docs.
Stop: `docker compose down` (preserves data volume).

## Run without Docker (SQLite fallback, locally verified)
```shell
python -m pip install fastapi uvicorn httpx pytest
python run_local.py
```
API and all three mock billers + worker start, with demo callback after 10 seconds. Ctrl+C shuts them down. Demo defaults are fake, non-production credentials. The dashboard can create a customer, top up, inquire, pay, show balances, history and ledger. Select AquaCo Refused for refund; TopUpNet Normal for asynchronous callback.

## Test and inspect
```sh
python -m pytest -q
```
If coverage and Ruff are installed: `ruff check app mock_billers tests`; see .github/workflows/ci-cd.yml for exact coverage command and PostgreSQL integration. Local trace-only estimate: `python scripts/local_coverage.py`.
Live REST mock smoke test after starting: `python scripts/smoke_live.py`.
Benchmark on an isolated DB (not user data): run local stack with DATABASE_URL set to an isolated SQLite file, then `python -m scripts.benchmark`.

## Repository
- app: modules and runtime; mock_billers: JSON REST, XML, asynchronous callbacks.
- migrations: relational schema; tests: unit, integration and eight hard cases.
- docs: requirements, Mermaid diagrams, ADRs, patterns, change request, prompt log and deployment.
- phase-1 tag: reconstructed requirements/design/CI skeleton. final tag: final source.
- Use the GitHub private repository, invite instructor and TAs; protect main and enable PR review. Remote upload and real Docker/hosted CI require network and Docker Desktop.
- Read docs/deployment.md for runner configuration, health check and rollback.
- No production authentication, authorization, real wallet funding or provider credentials: this is a classroom simulation.
