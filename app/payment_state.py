"""State pattern: each state's object defines and validates possible next states."""
from enum import StrEnum

class State(StrEnum):
    INITIATED = "Initiated"
    FUNDS_HELD = "FundsHeld"
    SENT = "SentToBiller"
    UNKNOWN = "Unknown"
    COMPLETED = "Completed"
    FAILED = "Failed"
    REFUNDED = "Refunded"
    REJECTED = "Rejected"

class PaymentState:
    allowed = frozenset()
    def __init__(self, current):
        self.current = current
    def move(self, target):
        if target not in self.allowed:
            raise ValueError(f"Illegal transition: {self.current} -> {target}")
        return target

class InitiatedState(PaymentState):
    allowed = frozenset({State.FUNDS_HELD, State.REJECTED})

class HeldState(PaymentState):
    allowed = frozenset({State.SENT})

class SentState(PaymentState):
    allowed = frozenset({State.COMPLETED, State.FAILED, State.UNKNOWN})

class UnknownState(PaymentState):
    allowed = frozenset({State.COMPLETED, State.FAILED})

class FailedState(PaymentState):
    allowed = frozenset({State.REFUNDED})

STATES = {
    State.INITIATED: InitiatedState, State.FUNDS_HELD: HeldState, State.SENT: SentState,
    State.UNKNOWN: UnknownState, State.FAILED: FailedState,
}
TERMINAL = frozenset({State.COMPLETED, State.REJECTED, State.REFUNDED})

def transition(current, target):
    current, target = State(current), State(target)
    return STATES.get(current, PaymentState)(current).move(target)
