"""Controlled improvement workflow. It records proposals; it never edits or deploys code."""
from . import evolution_store as store


def create_proposal(request):
    return store.create_proposal(request)


def evaluate(proposal_id, request):
    return store.evaluate_proposal(proposal_id, request.tests_passed, request.score, request.test_summary)


def review(proposal_id, approve):
    return store.review_proposal(proposal_id, approve)
