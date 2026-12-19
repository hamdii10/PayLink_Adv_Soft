import pytest
from app.payment_state import State, transition

def test_lifecycle_and_unknown():
    assert transition(State.INITIATED, State.FUNDS_HELD) == State.FUNDS_HELD
    assert transition(State.FUNDS_HELD, State.SENT) == State.SENT
    assert transition(State.SENT, State.UNKNOWN) == State.UNKNOWN
    assert transition(State.UNKNOWN, State.COMPLETED) == State.COMPLETED

def test_invalid_transitions_and_refund():
    with pytest.raises(ValueError):
        transition(State.UNKNOWN, State.REFUNDED)
    with pytest.raises(ValueError):
        transition(State.COMPLETED, State.INITIATED)
    assert transition(State.FAILED, State.REFUNDED) == State.REFUNDED
