# AI prompt log (current work session)
Tool: ChatGPT. Author: project owner and assistant; student must review. Dates are actual work date, not backdated.
| Date | Stage | Prompt / actual request or design instruction | AI response summary | Verdict |
|---|---|---|---|---|
| 2026-12-19 | Requirements | Explain entire PayLink brief in Arabic; retain technical terms and identify submissions. | Extracted 8 hard cases, architecture and reports. | Accepted for scope; source brief remains authority. |
| 2026-12-19 | Design | Propose a stack that can be quickly implemented and explained. | FastAPI, PostgreSQL, SQLAlchemy, RabbitMQ. | Fixed: SQLAlchemy and RabbitMQ not locally installed; choose explicit SQL and durable database event bus, allowing local SQLite fallback. |
| 2026-12-19 | Design | Define the lifecycle and timeout treatment. | Proposed an automatic Unknown state and no immediate refund. | Accepted, clarified asynchronous accepted responses are pending, never success. |
| 2026-12-19 | Data | Design tables and exact monetary accounting. | Proposed Decimal/NUMERIC and 15 tables. | Fixed: store integer piasters with exact Decimal parsing; avoids SQLite numeric affinity silently returning float. |
| 2026-12-19 | Planning | Start both phases from scratch under a short deadline. | Prioritized foundation, core implementation, tests, docs and demo. | Accepted; do not falsely represent late reconstruction as original November work. |
