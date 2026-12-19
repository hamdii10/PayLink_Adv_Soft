# AI prompt log (current work session)
Tool: ChatGPT. Student review and teammate review should be added by the team; do not claim reviews that did not happen. Dates reflect actual work.
| Date | Stage | Prompt / actual instruction | AI answer summary | Verdict |
|---|---|---|---|---|
| 2026-12-19 | Requirements | Explain the entire student brief in Egyptian Arabic, retaining technical English terms. | Explained all modules, rules, test cases, deliverables. | Accepted; the brief remains authoritative. |
| 2026-12-19 | Design | Propose a stack quick to implement and explain. | FastAPI, PostgreSQL, SQLAlchemy, RabbitMQ. | Fixed: SQLAlchemy/RabbitMQ unavailable locally; explicit SQL and durable DB event bus with SQLite fallback. |
| 2026-12-19 | Design | Define lifecycle and timeout semantics. | Unknown on timeout and hold maintained. | Accepted; clarify accepted is not confirmed, so stays pending/Unknown. |
| 2026-12-19 | Data | Design tables and exact accounting. | Decimal monetary amounts in SQL. | Fixed: integer piasters avoid SQLite numeric affinity silently returning binary floats. |
| 2026-12-19 | Planning | Start both phases from scratch with a short deadline. | Foundation, core, tests, docs, demo. | Accepted; tag documents reconstruction, not original November submission. |
| 2026-12-19 | Testing | Write failing fee, state and fraud tests before implementation. | RED commit initially fails at missing imports; domain implementation passes next. | Accepted and run; code/test timestamps actual. |
| 2026-12-19 | Design | Apply State pattern for lifecycle. | Generated transition dictionary with enum. | Fixed: state objects now validate allowed transitions rather than a bare map. |
| 2026-12-19 | Resilience | Decouple notification from payment. | Initially suggested RabbitMQ. | Fixed: RabbitMQ absent; durable database queue and worker. |
| 2026-12-19 | Reconciliation | Consume events and settle confirmed Unknown payments. | Early worker marked event processed before applying outcomes. | Fixed: apply idempotent outcomes before marking processed to prevent losing reconciliation after crash. |
| 2026-12-19 | CI | Install and measure pytest-cov, Ruff and PostgreSQL driver locally. | Package install failed in restricted environment. | Fixed: trace-based local estimate, genuine pytest results, keep official coverage and PostgreSQL in CI; no fictitious green run. |
| 2026-12-19 | Change request | Change only ElectroCo adapter for v2. | HMAC signing over compact JSON, piasters and renamed fields. | Accepted; v1/v2 full integration tests pass, commit diff confirms one file. |
| 2026-12-19 | Deployment | Run Docker Compose and push to GitHub locally. | Docker executable missing, GitHub network unresolved. | Fixed: local runner + SQLite fallback and manual push instructions; report Docker/remote pipeline unverified. |
