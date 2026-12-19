from pathlib import Path
from fpdf import FPDF
from fpdf.enums import MethodReturnValue
import re, math, json

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT.parent/"PayLink Submission"
OUT.mkdir(exist_ok=True)
NAVY=(18,40,60); INK=(27,45,60); TEAL=(13,130,122); MUTED=(99,118,134); PALE=(235,244,245); LINE=(217,226,232)
NAMES=["Ahmed Hamdy Kamal Eldeen","Hana Alaaeldin Abbas Fawzy Saleh"]

class Report(FPDF):
    def __init__(self,label):
        super().__init__("P","mm","A4")
        self.label=label
        self.set_margins(15,15,15); self.set_auto_page_break(True,16)
    def header(self):
        self.set_fill_color(*NAVY); self.rect(0,0,210,12,"F")
        self.set_text_color(255,255,255); self.set_font("Helvetica","B",9)
        self.set_xy(15,4); self.cell(95,4,"PAYLINK  /  ADVANCED SOFTWARE ENGINEERING")
        self.set_font("Helvetica","",8); self.set_x(137); self.cell(58,4,self.label,align="R")
        self.set_y(20)
    def footer(self):
        self.set_y(-11); self.set_draw_color(*LINE); self.line(15,self.get_y(),195,self.get_y())
        self.set_font("Helvetica","",8);self.set_text_color(*MUTED)
        self.cell(155,7,"PayLink | Academic simulation | 19 December 2026")
        self.cell(25,7,str(self.page_no()),align="R")
    def section_page(self,title,sub=None):
        self.add_page()
        self.set_text_color(*NAVY);self.set_font("Helvetica","B",19);self.multi_cell(180,8,title)
        self.set_draw_color(*TEAL);self.set_line_width(.8);self.line(15,self.get_y()+1,40,self.get_y()+1);self.ln(4)
        if sub:self.p(sub,9,muted=True)
    def section(self,text):
        self.ln(2);self.set_x(15);self.set_font("Helvetica","B",12);self.set_text_color(*TEAL);self.multi_cell(180,6,text)
    def p(self,text,size=10,muted=False):
        self.set_x(15);self.set_font("Helvetica","",size);self.set_text_color(*(MUTED if muted else INK));self.multi_cell(180,size*.47+1,text);self.ln(1)
    def bullets(self,items):
        for t in items:self.p("- "+t,10)
    def table(self,heads,rows,widths,size=9):
        self.set_font("Helvetica","B",size);self.set_fill_color(*NAVY);self.set_text_color(255,255,255)
        x=self.l_margin; y=self.get_y(); h=8
        for j,head in enumerate(heads):
            self.set_xy(x,y);self.cell(widths[j],h,head,border=0,fill=True)
            x+=widths[j]
        self.set_y(y+h); self.set_font("Helvetica","",size)
        for i,row in enumerate(rows):
            lh=size*.44+1.2
            lengths=[len(self.multi_cell(w-4,lh,str(v),dry_run=True,output=MethodReturnValue.LINES)) for w,v in zip(widths,row)]
            ht=max(lengths)*lh+4
            if self.get_y()+ht>279:
                self.add_page();self.set_font("Helvetica","",size)
            x=self.l_margin;y=self.get_y()
            self.set_fill_color(*(PALE if i%2==0 else (249,251,252)));self.set_text_color(*INK)
            for w,v in zip(widths,row):
                self.rect(x,y,w,ht,"F");self.set_xy(x+2,y+2);self.multi_cell(w-4,lh,str(v));x+=w
            self.set_y(y+ht)
        self.ln(3)
    def cover(self,title,subtitle,phase):
        self.add_page(); self.set_fill_color(*NAVY);self.rect(15,31,180,84,"F")
        self.set_xy(24,42); self.set_font("Helvetica","B",14);self.set_text_color(103,218,191);self.cell(160,8,"PayLink")
        self.set_xy(24,55);self.set_text_color(255,255,255);self.set_font("Helvetica","B",27);self.multi_cell(160,12,title)
        self.set_x(24);self.set_font("Helvetica","",12);self.multi_cell(160,7,subtitle)
        self.set_y(128);self.section("Project team")
        self.table(["Student name","Student status"],[(n,"Masters Students") for n in NAMES],[125,55],10)
        self.section("Submission context")
        self.p(phase)
        self.p("Repository: github.com/hamdii10/PayLink_Adv_Soft (private)")
        self.p("Source reference: PayLink Year Work Project - Student Brief, sections 2-7.")
        self.p("This record reflects the actual 19 December work session. No claim of an earlier on-time submission, prior teammate review, or unobserved remote pipeline is made.",9,True)

def box(p,x,y,w,h,text,fill=PALE):
    p.set_fill_color(*fill);p.set_draw_color(*LINE);p.rect(x,y,w,h,"DF")
    p.set_xy(x+2,y+2);p.set_font("Helvetica","B",8);p.set_text_color(*INK);p.multi_cell(w-4,4,text,align="C")
def arrow(p,x1,y1,x2,y2,label=None):
    p.set_draw_color(*TEAL);p.set_line_width(.5);p.line(x1,y1,x2,y2)
    a=math.atan2(y2-y1,x2-x1);p.line(x2,y2,x2-2.5*math.cos(a-.45),y2-2.5*math.sin(a-.45));p.line(x2,y2,x2-2.5*math.cos(a+.45),y2-2.5*math.sin(a+.45))
    if label:
        p.set_font("Helvetica","",7);p.set_text_color(*MUTED);p.set_xy((x1+x2)/2-12,(y1+y2)/2-4);p.cell(24,4,label,align="C")
def seq(p,participants,messages,y):
    xs=[25+i*(160/(len(participants)-1)) for i in range(len(participants))]
    for x,name in zip(xs,participants):
        box(p,x-13,y,26,12,name);p.set_draw_color(*LINE);p.line(x,y+12,x,y+18+len(messages)*11)
    for i,(a,b,label) in enumerate(messages):
        yy=y+18+i*11; arrow(p,xs[a],yy,xs[b],yy)
        p.set_xy(min(xs[a],xs[b])+1,yy-5);p.set_font("Helvetica","",8);p.set_text_color(*INK);p.cell(abs(xs[b]-xs[a])-2,4,label,align="C")
    p.set_y(y+18+len(messages)*11+5)

phase=Report("PHASE ONE RECORD")
phase.cover("Phase One\nRecord Document","Requirements, design and DevOps foundation","Phase 1: 30 points. Local tag: phase-1 (9a017fb); reconstructed foundation test passed.")
phase.section_page("1. Problem and scope","PayLink simulates a bill-payment and digital wallet backend for the Egyptian market.")
phase.section("Stakeholders");phase.table(["Stakeholder","Goal"],[
("Customer","Register, fund wallet, inquire and pay bills safely; receive status and receipts."),
("Agent","Assist customers; receive configurable commission on completion."),
("Admin","Manage services, billers, limits and fees."),
("Support","Search references, review states and reconciliation, block or unblock accounts."),
("Biller","Receive payments using its protocol and produce status/settlement results."),
("Engineering / operations","Protect financial correctness, deploy and monitor the system.")],[48,132])
phase.section("Scope and prioritization");phase.p("Must deliver three mock integrations (ElectroCo JSON REST, AquaCo SOAP-style XML and asynchronous TopUpNet), six core modules, exact ledger accounting, idempotency, legal state transitions and audit. Fraud checks and reconciliation support the mandatory hard cases. NetCo daily CSV integration and a separate completed-payment refund are optional.")
phase.section("Technology and architecture");phase.p("Python / FastAPI, relational PostgreSQL target with SQLite local fallback, explicit parameterized SQL and migrations, Pytest, Mermaid, Docker Compose, GitHub Actions. Layered modular monolith: interface -> application -> domain -> infrastructure. Phase 2 evolves notifications and reconciliation using a durable event bus plus worker.")
stories=[]
for line in (ROOT/"docs/requirements.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("| FR-"):
        stories.append([v.strip() for v in line.strip("|").split("|")])
for i in range(0,len(stories),7):
    phase.section_page(f"2. User stories {i+1}-{min(i+7,len(stories))}","Acceptance criteria use Given / When / Then. MoSCoW priorities preserve the brief.")
    phase.table(["ID / Priority","User story","Acceptance criteria"],[(a+" / "+b,c,d) for a,b,c,d in stories[i:i+7]],[29,61,90],9)
phase.section_page("3. Quality attributes and decisions")
phase.table(["Attribute","Measurable target"],[
("Correctness","Zero duplicate charges and zero negative balances in repeat / concurrency tests."),
("Performance","100 payments per second sustained for 60 seconds against mock billers."),
("Resilience","Failure of one biller does not halt another biller."),
("Modifiability","New biller changes only integration and configuration."),
("Auditability","100% of money movements have matching audit record, actor, time and reason."),
("Testability",">70% domain line coverage measured by CI.")],[47,133])
phase.section("Resolved ambiguities")
phase.bullets(["Daily limit counts principal by UTC day; held amount includes principal and service fee.","Sixth attempt in 60 seconds triggers a 10-minute block; a duplicate key returns before fraud checks.","Accepted asynchronous response is pending; timeout or pending becomes Unknown without automatic refund.","Money is stored as integer piasters, formatted with Decimal and half-up rounding.","Status re-queries at 1, 5 and 15 minutes from Unknown; after that await settlement.","NetCo and completed-payment refunds are optional; internet fee strategy is modeled."])
phase.section_page("4. Design: use cases and domain","Editable Mermaid sources: docs/design/use-case.mmd and domain-class.mmd.")
for y,actor,targets in [(44,"Customer","Register | Top up | Inquire | Pay | View history"),(66,"Agent","Assist payment | Earn commission"),(88,"Admin","Manage billers | Configure fee and limit"),(110,"Support","Search reference | Block account | Reconcile"),(132,"Biller","Inquiry / payment | Callback | Settlement")]:
    box(phase,17,y,32,14,actor);box(phase,67,y,125,14,targets);arrow(phase,49,y+7,67,y+7)
phase.set_y(153);phase.section("Core domain relationship")
box(phase,16,166,39,16,"Customer");box(phase,62,166,39,16,"Wallet");box(phase,108,166,39,16,"LedgerEntry");box(phase,154,166,39,16,"AuditLog")
for x in (55,101,147):arrow(phase,x,174,x+7,174)
box(phase,16,199,39,16,"Payment");box(phase,62,199,39,16,"PaymentHistory");box(phase,108,199,39,16,"Biller");box(phase,154,199,39,16,"Service")
arrow(phase,35,182,35,199);arrow(phase,55,207,62,207);arrow(phase,55,213,108,213);arrow(phase,147,207,154,207)
phase.set_y(225);phase.p("Customer owns Wallet and initiates Payment; Wallet derives balances from LedgerEntry. Payment tracks History and is routed to a Biller adapter. Biller has a Service. All money movements are audited.")
phase.section_page("5. Sequence diagrams","Editable sources: pay-bill.mmd and refund-failed.mmd.")
phase.section("Pay a bill - confirmed path")
seq(phase,["Customer","API","Payment","Ledger","Biller"],[(0,1,"Pay + key"),(1,2,"Validate"),(2,3,"Lock & hold"),(2,4,"Submit reference"),(4,2,"Confirmed"),(2,3,"Capture + audit"),(2,1,"Completed"),(1,0,"Receipt status") ],50)
phase.section("Failed payment - compensation")
seq(phase,["Biller","Payment","Ledger","Event bus"],[(0,1,"Definitive refusal"),(1,2,"Release held funds"),(2,1,"Released"),(1,3,"Refunded event") ],177)
phase.p("Timeout/accepted branch retains hold and sets Unknown. Retry or authoritative settlement later supplies final outcome.",9)
phase.section_page("6. Payment state and database model","Editable sources: payment-state.mmd and database-er.mmd.")
nodes={"Initiated":(18,43),"FundsHeld":(63,43),"SentToBiller":(108,43),"Unknown":(108,75),"Rejected":(18,75),"Completed":(155,43),"Failed":(108,107),"Refunded":(155,107)}
for label,(x,y) in nodes.items():box(phase,x,y,37,14,label)
for x,y,x2,y2 in [(55,50,63,50),(100,50,108,50),(145,50,155,50),(36.5,57,36.5,75),(126.5,57,126.5,75),(145,82,173.5,57),(126.5,89,126.5,107),(145,114,155,114)]:arrow(phase,x,y,x2,y2)
# Refusal directly from SentToBiller routes around Unknown.
phase.set_draw_color(*TEAL);phase.line(108,57,100,64);phase.line(100,64,100,114);arrow(phase,100,114,108,114)
phase.set_y(130);phase.p("Completed, Rejected and Refunded are terminal. Unknown is never refunded until definitive failure. Failed releases its hold, then Refunded.",9)
phase.section("ER overview (16 tables incl. migration bookkeeping)")
phase.table(["Ownership","Relational tables"],[
("Accounts / Wallet","users, wallets, ledger_entries, audit_logs"),
("Catalog / Fees","billers, services, fee_rules, system_settings"),
("Payments","payments, payment_history, commissions"),
("Events / Notifications","events, notifications"),
("Reconciliation","settlement_records, reconciliation_reports"),
("Infrastructure","schema_migrations")],[56,124],9)
phase.p("Primary/foreign keys and UNIQUE(user_id, idem_key) preserve integrity. Full ER source is supplied in docs/design/database-er.mmd; migration in final source.")
phase.section_page("7. DevOps foundation and AI record")
phase.section("Foundation verification");phase.table(["Item","Evidence / status"],[
("Local Git tag","phase-1 at 9a017fb; initial health endpoint, requirements, diagrams and CI skeleton."),
("Test","pytest: 1 passed against FastAPI health endpoint."),
("Docker","Dockerfile and compose.yaml with API + PostgreSQL; Docker execution not verified during Phase 1 snapshot."),
("CI","GitHub Actions checks lint, unit test and image build. Remote run awaiting push and network."),
("Repository","Private repository created by team; local origin set. Protected main and PR review require owner configuration.")],[48,132])
phase.section("Phase-one AI prompt record")
phase.table(["Stage","Prompt / answer summary","Verdict"],[
("Requirements","Explain student brief and all required deliverables.","Accepted; validated against brief."),
("Design","Choose quick stack: FastAPI, SQLAlchemy, RabbitMQ.","Fixed - explicit SQL, durable event bus and SQLite fallback."),
("Lifecycle","Explain timeout and pending outcomes.","Accepted; hold remains until confirmation."),
("Data","Design exact decimal monetary storage.","Fixed - integer piasters avoid SQLite float conversion."),
("Planning","Start from scratch and prioritize time.","Accepted; contemporaneous Git history only.")],[28,88,64],9)
phase.p("Complete requirements, acceptance criteria and diagram sources are in docs/. Prompt log is honest about the current session and must be reviewed by both team members.",9)
phase.output(str(OUT/"Phase One Record Document.pdf"))

final=Report("PHASE TWO FINAL REPORT")
final.cover("Phase Two\nFinal Report","Working system, design patterns, quality evidence and deployment","Phase 2: 60 points plus individual discussion (10 points). Working educational backend with 31 REST operations, three protocols and a relational wallet ledger.")
final.section_page("1. Architecture and modules","Layered modular monolith with separate worker processing durable events.")
box(final,16,44,47,15,"Dashboard / Swagger");box(final,81,44,47,15,"FastAPI routes");box(final,146,44,47,15,"Payment Service")
arrow(final,63,51.5,81,51.5);arrow(final,128,51.5,146,51.5)
box(final,16,76,47,15,"Accounts / ledger");box(final,81,76,47,15,"Fee / state / fraud");box(final,146,76,47,15,"Adapter factory")
arrow(final,169.5,59,104.5,76);arrow(final,169.5,59,169.5,76);arrow(final,104.5,91,39.5,91)
box(final,16,108,47,15,"PostgreSQL / SQLite");box(final,81,108,47,15,"Durable event bus");box(final,146,108,47,15,"Mock billers x3")
arrow(final,39.5,91,39.5,108);arrow(final,169.5,91,169.5,108);arrow(final,63,115.5,81,115.5)
box(final,81,137,47,15,"Worker");arrow(final,104.5,123,104.5,137)
final.set_y(158);final.table(["Module","Responsibility & source"],[
("Accounts / Wallet","Register, prepaid funds, held balance, ledger/audit; accounts.py"),
("Biller Catalog","Service/input field, enabled state, fee rules; catalog.py"),
("Payments","Orchestration, lock, idempotency, state and retry; payments.py"),
("Integration","HTTP clients and adapter registry; integrations/"),
("Fees / Fraud","Configurable exact-money strategy and ordered validation; fees.py, fraud.py"),
("Notifications","SMS/push/email jobs and retry; notifications.py"),
("Reconciliation","CSV ingestion and discrepancy reports; reconciliation.py"),
("Events","Durable publisher and subscriber processing; events.py, worker.py")],[48,132],9)
final.section_page("2. Correctness: payment and money")
final.section("Successful electricity payment");final.table(["Movement","Available (EGP)","Held (EGP)"],[
("Starting top-up","1,000.00","0.00"),("Hold bill + fee","647.50","352.50"),("ElectroCo confirms; capture","647.50","0.00")],[80,50,50],11)
final.p("Biller principal 350.00; service fee 2.50. Fee income is credited to PayLink account; agent commission (if involved) credits 40% of fee. Ledger entries and audit rows are committed together. All amounts are integer piasters, formatted with Decimal.")
final.section("State and failure handling");final.table(["Situation","Transition / accounting"],[
("Fraud or insufficient funds","Initiated -> Rejected; no hold."),
("Confirmed payment","Initiated -> FundsHeld -> SentToBiller -> Completed; capture once."),
("Definitive refusal","SentToBiller -> Failed -> Refunded; release hold."),
("Timeout / pending","SentToBiller -> Unknown; hold remains. Retry after 1, 5, 15 minutes."),
("Later confirmation","Unknown -> Completed or Failed -> Refunded. No immediate refund for Unknown."),
("Duplicate key/callback","Unique key and locked payment record return original result; extra callbacks audit-logged.")],[54,126])
final.section("Concurrency");final.p("SQLite uses BEGIN IMMEDIATE, PostgreSQL uses SELECT FOR UPDATE on customer/wallet rows. The external biller call is outside the hold transaction. Resolution locks the payment and affected accounts, posts monetary changes and event atomically.")
final.section_page("3. REST API, relational schema and rules")
final.p("OpenAPI generated by FastAPI exposes 31 documented operations. Key endpoint groups:")
final.table(["Group","Examples"],[
("Accounts / wallet","POST /accounts/register; GET /accounts/{id}; POST /wallets/{id}/topup; GET /wallets/{id}/balance and transactions"),
("Catalog / fees","GET /billers; POST /billers; PATCH /billers/{id}; POST /billers/{id}/disable; PATCH /billers/{id}/fee"),
("Payments","POST /bills/inquiry; POST /payments; GET /payments/{reference}; GET /payments/{reference}/history"),
("Callbacks / events","POST /callbacks/topupnet; POST /system/process-events; GET /notifications"),
("Reconciliation / admin","POST /reconciliation/import; GET /reconciliation/reports; GET /audit-logs; GET /health; GET /reports/daily")],[49,131])
final.section("Data and migrations")
final.p("16 relational tables including users, wallets, ledger_entries, billers, services, fee_rules, payments, history, commissions, notifications, events, settings, audit logs, settlement records, reconciliation reports and schema migrations. SQL migration: migrations/001_initial.sql.")
final.section("Configured business rules");final.table(["Policy","Value"],[
("Daily / single amount","5,000 basic / 30,000 verified; single 5-10,000 EGP"),
("Fees","Electricity/water 2.50; mobile 1.5% min 1; internet strategy 2/4"),
("Commission","40% of service fee"),
("Velocity / timeout",">5 attempts/60 sec -> block 10 min; 10 sec biller timeout"),
("Promotion / retries","Configured epoch interval sets fee 0; status re-query 1,5,15 min; notification initial + 3 retries")],[57,123])
final.section_page("4. Design patterns: integration and fees")
final.table(["Pattern / code","Problem and before concept","AI refinement / critique and final design"],[
("Adapter\napp/integrations/","Payment code would handle REST, XML and async separately in if/else branches.","AI: introduce inquire/pay/status port. Critique: generic parser hides protocol-specific rules. Final: separate adapters with common Result contract."),
("Factory\napp/integrations/__init__.py","Orchestrator would instantiate direct provider classes.","AI: select by provider identifier. Critique: hardcoded if chain requires orchestrator edits. Final: registry maps names to adapter classes and permits new registration."),
("Strategy\napp/fees.py","Fee arithmetic in one conditional function, potentially using floats.","AI: separate fixed, percentage, tiered strategies. Critique: rule values must be configurable and exact. Final: strategies consume integer piasters / Decimal, plus promotion decorator.")],[43,61,76],9)
final.section("Code excerpts (representative)")
final.p("Adapter: adapter = factory.get(key, timeout); result = adapter.pay(reference, account, amount, mode)")
final.p("Factory: self.adapters[key](transport=self.transport, timeout=timeout)")
final.p("Strategy: PromotionFee(base, active).calculate(amount)")
final.p("The before concepts are explanatory baselines, not invented historical code. Git shows real TDD commits; full pattern notes in docs/patterns/catalogue.md.",9,True)
final.section_page("5. Design patterns: lifecycle and events")
final.table(["Pattern / code","Problem and before concept","AI refinement / critique and final design"],[
("State\napp/payment_state.py","Status string could be overwritten freely.","AI: enum and transition map. Critique: map alone lacks explicit state behaviors. Final: State objects validate legal targets; terminal base state accepts none."),
("Chain of Responsibility\napp/fraud.py","One long procedure intermixes daily limit, velocity and balance logic.","AI: separate checks. Critique: must run before hold under account lock. Final: Rule.handle passes context to next only when current check passes."),
("Observer / event bus\napp/events.py","Payment waits synchronously for SMS and reconciliation.","AI: independent subscribers. Critique: memory-only event loss and external broker unavailable. Final: durable events table, separate worker, unique notification channel keys and replay-safe reconciliation.")],[46,58,76],9)
final.section("Code excerpts")
final.p("State: STATES.get(current, PaymentState)(current).move(target)")
final.p("Chain: current.next = following; rules[0].handle(context)")
final.p("Observer: emit(c, 'PaymentCompleted', {'reference': reference, 'reason': reason}, at)")
final.section_page("6. Architecture decisions and quality")
final.table(["ADR","Alternatives / trade-offs and decision"],[
("001 Architecture","Modular monolith vs microservices. Monolith is simple, atomic and local-friendly; microservices isolate scale/failure but add distributed transaction complexity. Choose layered modular monolith."),
("002 Communication","Synchronous direct calls vs durable asynchronous events. Direct calls propagate notification outage; events permit eventual delivery with worker overhead. Choose DB-backed event bus for notifications and reconciliation."),
("003 Data ownership","Shared relational DB vs per-service DB. Shared DB protects atomic ledger and outbox; private stores need distributed consistency. Choose physical shared DB with logical module ownership.")],[49,131])
final.section("Quality analysis")
final.bullets(["Performance: short wallet locks and external I/O outside transaction; SQLite serializes writes. Benchmark did not reach target; pool HTTP connections, tune PostgreSQL, indexes and workers, retest.","Availability: biller failures become Unknown; event queue is durable while worker retries. Single database remains shared failure domain; mock records in memory may be lost on mock restart.","Modifiability: provider protocol hidden behind adapter and factory; v2 commit changes one integration file. Independent fee strategies and event subscribers reduce impact.","Auditability: every ledger movement and administrative action writes actor, reason and timestamp. Tested ledger/audit matching."])
final.section_page("7. Verification: mandatory hard cases")
final.table(["#","Tested case","Observed result"],[
("1","Duplicate payment key","PASS - one payment, one capture."),
("2","Timeout (simulated 12 sec in automated test)","PASS - state Unknown, funds remain held."),
("3","AquaCo XML refusal","PASS - Failed then Refunded; clear SMS reason."),
("4","Two concurrent payments from one wallet","PASS - one succeeds, one rejected, no negative balance."),
("5","SMS down","PASS - payment completes; initial + three retries, undelivered."),
("6","Repeated TopUpNet callback","PASS - one capture; duplicate result audited."),
("7","Settlement lists locally refunded payment","PASS - state mismatch report, no automatic charge."),
("8","Add new provider adapter","PASS - registration/catalog only; payment module untouched.")],[12,85,83],10)
final.section("Other integration checks")
final.p("Fee inquiry, commission, promotion, audit consistency, verification, velocity block, three status retries, settlement confirmation, independent biller resilience, admin catalog, idempotency conflicts, limits, health, and v2 signature rejection.")
final.section("TDD history");final.p("RED f53bfab: fee, state and fraud tests written and failed on missing imports. GREEN 284aff9: implementation; 7 tests passed. REFACTOR 44250cc: state object refinement and replay-safe event processing; 21 passed, one PostgreSQL test skipped locally.")
final.section_page("8. Test, coverage and live measurements")
final.table(["Measurement","Actual result"],[
("Automated pytest","21 passed; 1 skipped (real PostgreSQL test needs TEST_POSTGRES_URL)."),
("Local trace estimate","307 of 329 domain executable lines observed (93.3%); not coverage.py. Official CI uses pytest-cov threshold >70%."),
("Correctness","Duplicate, concurrency and audit assertions passed."),
("Live four HTTP services","All health endpoints OK. ElectroCo 352.50 Completed; AquaCo 227.50 Refunded; TopUpNet 101.50 Unknown, then callback Completed."),
("Live benchmark","Initial: 1,007 over 60.66 sec (16.6/s). After HTTP pooling + SQLite WAL: 5,021 over 60.57 sec (82.89/s). Target 100/sec NOT met on fallback."),
("API documentation","31 REST operations in exported OpenAPI JSON.")],[62,118],10)
final.section("Interpretation")
final.p("Performance gap: real HTTP against ElectroCo mock on local SQLite. The benchmark used 16 parallel clients and seeded demo wallets; this is not a PostgreSQL capacity claim. Reusing HTTP client connections and SQLite WAL improved throughput by ~5x. Further optimize on PostgreSQL, profile lock contention and retest.")
final.p("The full PostgreSQL migration and integration test, Ruff and official coverage are configured for CI but not yet verified in the restricted work environment. No green Actions run or Docker deployment is claimed.")
final.section_page("9. ElectroCo v2 change request")
final.table(["Contract","v1","v2"],[
("Identifier","meter_number","meter_id"),
("Payment ID","reference","payment_id"),
("Money","EGP string (350.00)","integer piasters (35000)"),
("Response","status, reason","payment_state, detail"),
("Authentication","none (mock v1)","X-Signature HMAC-SHA256 over exact JSON body")],[45,65,70],10)
final.section("Change containment")
final.p("Git commit 242b0e13cf595655931e835e2fd6df5238be2f1a changed only app/integrations/electroco.py. Other modules remained unchanged in the change-request diff. Both contracts were already supported by the mock server. 20 tests passed before and after the change; explicit unsigned request rejection increased the final suite to 21.")
final.section("Verification command");final.p("git show --name-only --format=oneline 242b0e1")
final.p("The adapter translates all provider-specific names and encodes a deterministic compact JSON request. Signature is calculated using a local demo secret (environment override supported) and the exact transmitted bytes. Wallet and Payment continue to receive the common Result contract.")
final.section_page("10. Pipeline and deployment comparison")
final.section("CI/CD workflow")
final.p("Push / PR -> install -> Ruff -> pytest incl. PostgreSQL and coverage XML -> image build -> compose up -> health check -> cleanup. Optional main deployment uses self-hosted runner label paylink and repository variable LOCAL_RUNNER_ENABLED=true. Runner must be provisioned before enabling.")
final.section("Local deployment / rollback")
final.p("Docker: docker compose up --build -d --wait; curl http://localhost:8000/health. Local verified fallback: python run_local.py (SQLite/API/three mocks/worker). Roll back to previous verified commit, rebuild stack, health-check and preserve DB volume; restore backup for incompatible schema.")
final.table(["Option","Cost","Scaling / risk"],[
("Local Compose","Local laptop resources; no cloud bill","Single host; easiest lab setup, limited uptime."),
("Cloud VM","VM hours, disk, transfer, backup","Vertical scaling; OS maintenance, security and failure domain."),
("Managed containers","CPU/memory usage, requests, network; database separate","Independent container autoscaling; provider dependencies and recurring cost.")],[45,60,75],9)
final.p("Costs qualitative: region, workload and provider were unspecified. The local target is appropriate for course demonstration.")
final.section_page("11. AI lessons and submission readiness")
final.section("Prompt log and judgment")
final.p("Prompt log contains 12 entries: 5 foundational and 7 additional implementation/change/deployment entries. Examples of fixed suggestions: unavailable SQLAlchemy/RabbitMQ; decimal SQLite affinity; bare transition map; premature event acknowledgement; unavailable local pytest-cov/Ruff/driver; no remote connectivity. Lessons: verify protocol contracts, protect atomicity, test all failure cases, document actual rather than assumed results.")
final.section("Evidence and limitations")
final.bullets(["Repo files, tags, 6 Mermaid diagrams, three ADRs, pattern catalogue, README, 31-endpoint OpenAPI, screenshots and tests are supplied.","Local Git commits/tags exist; push to private remote and enforce branch protection/TA access from an authenticated GitHub session. No remote Actions green status claimed.","Docker Desktop installed by student late in session but not discoverable in executor; Docker/PostgreSQL deployment still requires verification. Local HTTP fallback verified.","Performance target not reached in SQLite benchmark (82.89/s after optimization). Auth/RBAC and real payment credentials outside prototype; NetCo optional, completed-payment refund excluded.","Team roles and peer review must be confirmed by team. Demo walkthrough is provided; upload actual recording and paste accessible URL, show observed deployment status."])
final.section("Discussion focus")
final.p("Explain adapter isolation, ledger vs overwritten balance, Unknown vs definitive failure, how row locks + idempotency prevent double charge, event-driven notifications, v2 diff, and limitations. Try adding a fee rule or Biller adapter with a test.")
final.output(str(OUT/"Phase Two Final Report.pdf"))
print("Reports written:",OUT)



