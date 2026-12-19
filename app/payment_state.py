"""State machine: only the brief's transitions are legal."""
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

EDGES = {
    State.INITIATED: {State.FUNDS_HELD, State.REJECTED},
    State.FUNDS_HELD: {State.SENT},
    State.SENT: {State.COMPLETED, State.FAILED, State.UNKNOWN},
    State.UNKNOWN: {State.COMPLETED, State.FAILED},
    State.FAILED: {State.REFUNDED},
}
TERMINAL = {State.COMPLETED, State.REJECTED, State.REFUNDED}

def transition(current, target):
    current, target = State(current), State(target)
    if target not in EDGES.get(current, set()):
        raise ValueError(f"Illegal transition: {current} -> {target}")
    return target
