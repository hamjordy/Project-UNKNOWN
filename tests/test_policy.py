from unknown_core.policy import evaluate_action
from unknown_core.schemas import ActionProposal


def make_proposal(risk="low", external=False):
    return ActionProposal(
        action_type="internal.analysis",
        description="Test proposal",
        risk=risk,
        requests_external_effect=external,
    )


def test_low_risk_internal_action_is_allowed():
    decision = evaluate_action(make_proposal())
    assert decision.allowed is True
    assert decision.requires_approval is False


def test_high_risk_action_requires_approval():
    decision = evaluate_action(make_proposal("high"))
    assert decision.allowed is False
    assert decision.requires_approval is True


def test_external_action_disabled_by_default():
    decision = evaluate_action(make_proposal("low", external=True))
    assert decision.allowed is False
    assert decision.requires_approval is True
