"""Chain of Responsibility: ordered independent fraud rules."""
from dataclasses import dataclass

@dataclass(frozen=True)
class FraudContext:
    amount: int
    available: int
    total: int
    used_today: int
    daily_limit: int
    min_amount: int
    max_amount: int
    attempts: int
    velocity_limit: int
    blocked: bool

class Rule:
    def __init__(self, predicate, reason):
        self.predicate = predicate
        self.reason = reason
        self.next = None
    def handle(self, context):
        if self.predicate(context):
            return self.reason
        return self.next.handle(context) if self.next else None

def check(context):
    rules = [
        Rule(lambda c: c.blocked, "Account blocked"),
        Rule(lambda c: not c.min_amount <= c.amount <= c.max_amount, "Outside single payment limits"),
        Rule(lambda c: c.used_today + c.amount > c.daily_limit, "Daily limit exceeded"),
        Rule(lambda c: c.attempts >= c.velocity_limit, "Velocity limit exceeded"),
        Rule(lambda c: c.available < c.total, "Insufficient funds"),
    ]
    for current, following in zip(rules, rules[1:]):
        current.next = following
    return rules[0].handle(context)
