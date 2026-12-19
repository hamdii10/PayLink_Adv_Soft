from app.fraud import FraudContext, check

def ctx(**kwargs):
    defaults = dict(amount=35000, available=100000, total=35250, used_today=0,
                    daily_limit=500000, min_amount=500, max_amount=1000000,
                    attempts=0, velocity_limit=5, blocked=False)
    return FraudContext(**(defaults | kwargs))

def test_fraud_rule_chain():
    assert check(ctx()) is None
    assert check(ctx(blocked=True)) == "Account blocked"
    assert check(ctx(amount=100)) == "Outside single payment limits"
    assert check(ctx(used_today=480000)) == "Daily limit exceeded"
    assert check(ctx(attempts=5)) == "Velocity limit exceeded"
    assert check(ctx(available=100)) == "Insufficient funds"
