"""Exact money and Strategy pattern for configurable fees."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Protocol

def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise ValueError("Invalid amount")
        return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError("Invalid money amount") from exc

def egp(value):
    return f"{Decimal(value) / 100:.2f}"

class FeeStrategy(Protocol):
    def calculate(self, amount: int) -> int: ...

@dataclass(frozen=True)
class FixedFee:
    value: int
    def calculate(self, amount: int) -> int:
        return self.value

@dataclass(frozen=True)
class PercentageFee:
    rate: str
    minimum: int
    def calculate(self, amount: int) -> int:
        fee = int((Decimal(amount) * Decimal(self.rate) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return max(self.minimum, fee)

@dataclass(frozen=True)
class TieredFee:
    threshold: int
    low: int
    high: int
    def calculate(self, amount: int) -> int:
        return self.low if amount <= self.threshold else self.high

@dataclass(frozen=True)
class PromotionFee:
    inner: FeeStrategy
    active: bool
    def calculate(self, amount: int) -> int:
        return 0 if self.active else self.inner.calculate(amount)

def strategy(rule, now):
    kind = rule["kind"]
    if kind == "fixed":
        base = FixedFee(rule["fixed"])
    elif kind == "percentage":
        base = PercentageFee(rule["rate"], rule["minimum"])
    elif kind == "tiered":
        base = TieredFee(rule["threshold"], rule["low"], rule["high"])
    else:
        raise ValueError("Unknown fee strategy")
    active = rule.get("promotion_start") is not None and rule["promotion_start"] <= now <= rule.get("promotion_end", 0)
    return PromotionFee(base, active)
