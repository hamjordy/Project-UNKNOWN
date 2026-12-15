from .schemas import ActionProposal, PolicyDecision


def evaluate_action(
    proposal: ActionProposal,
    allow_external_actions: bool = False,
) -> PolicyDecision:
    # Phase 1 never auto-approves consequential external side effects.
    if proposal.risk in {"high", "critical"}:
        return PolicyDecision(
            allowed=False,
            requires_approval=True,
            reason="High-impact actions are blocked pending explicit human approval.",
        )

    if proposal.requests_external_effect and not allow_external_actions:
        return PolicyDecision(
            allowed=False,
            requires_approval=True,
            reason="External effects are disabled by policy.",
        )

    if proposal.risk == "medium":
        return PolicyDecision(
            allowed=False,
            requires_approval=True,
            reason="Medium-risk actions require explicit approval in Phase 1.",
        )

    return PolicyDecision(
        allowed=True,
        requires_approval=False,
        reason="Low-risk internal proposal passed the Phase 1 policy gate.",
    )
