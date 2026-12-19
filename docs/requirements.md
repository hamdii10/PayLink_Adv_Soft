# PayLink â€” Requirements Pack

## Problem and stakeholders
PayLink simulates an Egyptian bill-payment service. Customers fund a digital wallet, inquire about a utility bill and pay it; agents can earn commission. The system must protect funds, reconcile with billers and provide clear audit trails. Stakeholders: customer, agent, support employee, admin, biller, engineering team, operations/TA.

## User stories and acceptance criteria
| ID | Priority | Story | Given / When / Then |
|---|---|---|---|
| FR-1 | Must | As a customer I can register. | Given a new name, when registered, then a basic account and empty wallet exist. |
| FR-2 | Should | As an admin I can verify a customer. | Given a basic account, when verified, then its daily limit rises to 30,000 EGP. |
| FR-3 | Must | As a customer I can inspect my wallet. | Given ledger entries, when viewing the wallet, then available/held balances and history reflect them. |
| FR-4 | Must | As a customer I can top up. | Given a positive amount, when a simulated top-up succeeds, then available funds increase once. |
| FR-5 | Must | As an auditor I can trace funds. | Given a money movement, when committed, then an immutable ledger entry and audit record exist. |
| FR-6 | Must | As an admin I can manage billers. | Given a biller, when added, edited or disabled, then catalog and eligibility reflect the change. |
| FR-7 | Must | As a customer I can browse services. | Given active billers, when catalog is requested, then services and required fields are displayed. |
| FR-8 | Must | As a customer I can inquire. | Given valid bill details, when inquiry succeeds, then amount, fee and total are returned. |
| FR-9 | Must | As a customer I can pay. | Given adequate funds and valid bill details, when accepted by biller, then money is held then captured. |
| FR-10 | Must | As a customer I can safely retry. | Given a repeated idempotency key, when resubmitted with the same inputs, then the original result returns without additional debit. |
| FR-11 | Must | As a support employee I see valid states. | Given a payment, when transitioning, then only listed lifecycle edges are accepted. |
| FR-12 | Must | As a customer I recover failed holds. | Given funds held and definitive biller failure, when processed, then funds are released and status becomes Refunded. |
| FR-13 | Must | As a customer I see uncertain payments. | Given no definitive response for 10 seconds, when timed out, then status is Unknown, funds stay held, and status is re-queried after 1, 5, 15 minutes. |
| FR-14 | Must | As TopUpNet I submit results asynchronously. | Given an accepted payment, when the signed mock callback repeats, then one terminal outcome is applied. |
| FR-15 | Must | As a customer I use multiple billers. | Given REST, XML and asynchronous billers, when selecting each, then a protocol adapter handles the request. |
| FR-16 | Must | As a product manager I configure fees. | Given fixed, percentage, tiered or promotion rules, when quoted, then exact configured fee applies. |
| FR-17 | Should | As an agent I earn commission. | Given agent-assisted completed payment, when captured, then 40% of fee is credited once. |
| FR-18 | Must | As a compliance officer I enforce limits. | Given amount outside 5-10,000 EGP or daily limit, when submitted, then rejected with reason. |
| FR-19 | Should | As a fraud officer I limit velocity. | Given 5 attempts in 60 seconds, when sixth is made, then account is blocked for 10 minutes. |
| FR-20 | Must | As support I find payments. | Given a reference, when searched, then the state history and details are shown. |
| FR-21 | Should | As support I block accounts. | Given a customer, when manually blocked or unblocked, then fraud rules reflect it. |
| FR-22 | Must | As a customer I receive outcomes. | Given completed or refunded payment, when processed, then SMS and push jobs are created. |
| FR-23 | Should | As operations I recover notifications. | Given failed delivery, when 3 retries fail, then delivery is marked undelivered without reversing payment. |
| FR-24 | Should | As admin I update policy. | Given valid fee and limit values, when updated, then subsequent requests use stored configuration. |
| FR-25 | Must | As auditor I see administrative actions. | Given admin action or movement, when committed, then actor, time and reason are logged. |
| FR-26 | Should | As support I reconcile nightly. | Given settlement records, when reconciliation runs, then missing, amount or state mismatches are flagged. |
| FR-27 | Could | As a customer I request a completed refund. | Given completed payment, when approved, then a separate compensating operation is reviewed; not a lifecycle reversal. |
| FR-28 | Could | As an admin I see totals. | Given transactions, when reporting daily totals, then fees, commission and failures are summarized. |

## Six measurable NFRs
| Quality | Target | Measurement |
|---|---|---|
| Correctness | 0 duplicate charges and 0 negative balances | Repeat and concurrent payment tests |
| Performance | 100 payments/s sustained for one minute | Benchmark against mocks, report observed rate and failures |
| Resilience | One biller offline does not stop other billers | Integration test with failing adapter |
| Modifiability | New biller changes only integration/configuration | Diff and registration test |
| Auditability | 100% monetary moves audited | Compare ledger entries to audit identifiers |
| Testability | More than 70% domain line coverage | pytest-cov in CI |

## Decisions and ambiguities
- Daily/single limits count principal, not fee; wallet hold includes both. UTC calendar day is used for reproducibility.
- A sixth payment attempt within 60 seconds triggers a 10-minute block; duplicate key returns before fraud checks.
- Unknown holds never auto-refund. Retry status queries at offsets 60, 300 and 900 seconds; only explicit refusal or settlement certainty can release.
- All storage money is integer piasters; Decimal rounding half-up at boundaries, never binary float.
- "Accepted" asynchronous response is pending, not completion; leave held and enter Unknown until confirmed.
- NetCo integration is optional; tiered fee strategy remains available; completed refund FR-27 is explicitly outside minimum scope.
- Mock biller bill amounts and account number/phone validation are simulated, not real data.
- Phase 1 reconstructed in current session; no claim of past submission or teammate approval.
