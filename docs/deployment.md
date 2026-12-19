# Deployment, health and rollback

## Local operation
Install Docker Desktop (Docker Engine + Compose v2) and start it. From project root:
```sh
docker compose up --build -d --wait
curl http://localhost:8000/health
```
Swagger: http://localhost:8000/docs; dashboard: http://localhost:8000.
The services include PostgreSQL, API, three isolated mock billers and worker. Demo secrets and database passwords are local-only. Supply environment-secret values for any real deployment; educational simulation only.

Windows fallback (actual verification on workstation): `python -m pip install fastapi uvicorn httpx pytest`, then `python run_local.py`. SQLite is used if DATABASE_URL is absent; this path avoids unavailable Docker, not the intended production deployment.

## Pipeline
Every push and PR triggers GitHub Actions: install dependencies, lint with Ruff, pytest with domain coverage threshold 70%, PostgreSQL integration test, build Compose images, start a temporary stack and check /health. Coverage XML is an artifact. Real on-main local deployment is enabled by repository variable LOCAL_RUNNER_ENABLED=true, labels self-hosted and paylink; configure a runner on team laptop with Docker. Leave disabled until a runner is provisioned (otherwise runs queue). If using local compose instead, run the same commands after pull. No hosted execution claimed until GitHub run exists.

## Rollback
Record the previous known-good commit before updating. If the health check fails, inspect `docker compose logs api worker`; check out the earlier verified revision and run `docker compose up --build -d --wait`. Do not delete the database volume. If migration is incompatible, restore a tested database backup before restarting; prototype has a forward-only initial schema.

## Deployment comparison
| Option | Cost model | Scaling | Risk |
|---|---|---|---|
| Local Compose | No cloud hosting charge; laptop power/time | One host, limited CPU, storage and failover | Device outage; no public access; good for lab |
| Cloud VM | VM hours + disk + network + backup; operator time | Vertical scaling first, multiple VMs with load balancer later | Patch OS, secrets, backups and security yourself |
| Managed container service | CPU/memory time, requests/network, managed DB separately | Autoscaling containers; DB throughput is bottleneck | Provider dependencies, recurring cost, deployment complexity |
Costs are qualitative because region, actual traffic and provider price were not specified; do not invent quotes. Choose local Compose for the project; production would use managed relational DB and a durable broker plus security review.
