"""Small database adapter; identical parameterized SQL for SQLite and PostgreSQL."""
import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "app/config.json").read_text(encoding="utf-8"))

def now():
    return int(time.time())

def uid():
    return uuid.uuid4().hex

class Connection:
    def __init__(self, raw, postgres):
        self.raw = raw
        self.postgres = postgres
    def execute(self, sql, args=()):
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.raw.execute(sql, args)
    def one(self, sql, args=()):
        row = self.execute(sql, args).fetchone()
        return dict(row) if row is not None else None
    def all(self, sql, args=()):
        return [dict(row) for row in self.execute(sql, args).fetchall()]
    def lock(self, sql, args=()):
        return self.one(sql + (" FOR UPDATE" if self.postgres else ""), args)

class Database:
    def __init__(self, url=None):
        self.url = url or os.getenv("DATABASE_URL", str(ROOT / "paylink.db"))
        self.postgres = self.url.startswith(("postgresql://", "postgres://"))
    def connect(self):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row
            return psycopg.connect(self.url, row_factory=dict_row)
        db = sqlite3.connect(self.url, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        return db
    @contextmanager
    def transaction(self, write=True):
        raw = self.connect()
        try:
            if not self.postgres:
                raw.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield Connection(raw, self.postgres)
            raw.commit()
        except BaseException:
            raw.rollback()
            raise
        finally:
            raw.close()
    def initialize(self):
        if not self.postgres:
            raw = self.connect()
            try:
                raw.execute("PRAGMA journal_mode=WAL")
            finally:
                raw.close()
        with self.transaction() as c:
            c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at BIGINT NOT NULL)")
            for path in sorted((ROOT / "migrations").glob("*.sql")):
                if c.one("SELECT version FROM schema_migrations WHERE version=?", (path.name,)):
                    continue
                for stmt in path.read_text(encoding="utf-8").split(";"):
                    if stmt.strip():
                        c.execute(stmt)
                c.execute("INSERT INTO schema_migrations VALUES (?,?) ON CONFLICT DO NOTHING", (path.name, now()))
            c.execute("INSERT INTO users(id,name,role,created_at) VALUES (?,?,?,?) ON CONFLICT DO NOTHING",
                      ("__paylink__", "PayLink fee income", "system", now()))
            c.execute("INSERT INTO wallets VALUES (?,?) ON CONFLICT DO NOTHING", ("__paylink__", now()))
            for key, value in CONFIG.items():
                if key != "billers":
                    c.execute("INSERT INTO system_settings VALUES (?,?) ON CONFLICT DO NOTHING", (key, json.dumps(value)))
            for b in CONFIG["billers"]:
                c.execute("INSERT INTO billers VALUES (?,?,?,?) ON CONFLICT DO NOTHING", (b["id"], b["name"], b["adapter"], b["active"]))
                c.execute("INSERT INTO services VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                          (b["id"], b["id"], b["service"], b["input_field"], CONFIG["min_amount"], CONFIG["max_amount"], b["active"]))
                c.execute("INSERT INTO fee_rules VALUES (?,?) ON CONFLICT DO NOTHING", (b["id"], json.dumps(b["fee"])))

def settings(c):
    return {r["key"]: json.loads(r["value"]) for r in c.all("SELECT * FROM system_settings")}

def audit(c, actor, action, entity, reason, at=None):
    c.execute("INSERT INTO audit_logs VALUES (?,?,?,?,?,?)", (uid(), actor, action, entity, reason, at or now()))

def emit(c, event_type, payload, at=None):
    c.execute("INSERT INTO events VALUES (?,?,?,?,NULL)", (uid(), event_type, json.dumps(payload), at or now()))
