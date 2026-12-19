"""Real PostgreSQL integration is executed when TEST_POSTGRES_URL is set in CI."""
import os
import pytest
from app.db import Database
from app.accounts import register, topup, balance

@pytest.mark.skipif(not os.getenv("TEST_POSTGRES_URL"), reason="PostgreSQL available in Docker / CI")
def test_postgres_migrations_and_atomic_ledger():
    db = Database(os.environ["TEST_POSTGRES_URL"])
    db.initialize()
    with db.transaction() as c:
        customer = register(c, "CI integration")
        topup(c, customer["id"], 10000)
        assert balance(c, customer["id"]) == {"available":10000, "held":0}
        assert c.one("SELECT COUNT(*) AS n FROM schema_migrations")["n"] >= 1
