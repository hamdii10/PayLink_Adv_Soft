# Design pattern catalogue
| Pattern | Before (illustrative baseline) | AI refactoring instruction | Example suggestion | Critique and final implementation |
|---|---|---|---|---|
| Adapter | Payment service parses each biller protocol inline | Isolate REST JSON, XML and callback billers behind a uniform port | A common inquire/pay/status interface | Avoid one generic parser; separate modules preserve protocol differences. app/integrations/{electroco,aquaco,topupnet}.py |
| Factory | if/elif branch in orchestration selecting a client | Choose an integration with a registry | A factory with classes keyed by adapter name | Hardcoded branches would violate extension rule; registry accepts new adapters via register(). app/integrations/__init__.py |
| Strategy | if biller is mobile compute percentage, else fixed | Encapsulate configurable fee calculations with exact decimal | Fixed/percentage/tiered and promotion decorator | Reject float percentages or hardcoded numbers; use integer piasters and stored rules. app/fees.py |
| State | status string overwritten freely | Enforce the transition graph as explicit state objects | Map state to allowable target | A raw map only is not a full State implementation; polymorphic objects own allowed transitions and terminal state rejects all. app/payment_state.py |
| Chain of Responsibility | Fraud checks in a long conditional | Separate account, amount, daily, velocity and balance rules | Ordered validation chain | Avoid throwing after money reserved; run under account lock before hold. app/fraud.py |
| Observer | Payment synchronously calls SMS | Publish payment outcomes to independent consumers | Event bus with handlers | In-memory-only bus loses events after process crash, and broker unavailable locally; persist the event in same DB transaction and use worker. app/events.py, app/notifications.py |

The before snippets above are illustrative comparison points, not falsely claimed historical source snapshots. Phase-one tag contains baseline health API only; transparent TDD commits contain tests before implementation.
