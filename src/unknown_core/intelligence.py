"""Deterministic intelligence layer.

This first engine creates auditable analysis proposals without calling external
models, executing code, or performing external actions. A model provider can be
added behind this boundary later without changing the API contract.
"""
from .schemas import IntelligenceAnalysis, IntelligenceRequest


_RISK_TERMS = {
    "external_communication": ("email", "mail", "bericht sturen", "dm sturen", "posten", "publiceren"),
    "financial": ("betalen", "koop", "kopen", "koopt", "kopen", "bestel", "bestellen", "overmaken", "investeren", "aanschaffen"),
    "destructive": ("verwijderen", "wissen", "formatteren", "delete", "destroy"),
    "privileged": ("administrator", "adminrechten", "systeeminstellingen", "registry"),
    "personal_data": ("wachtwoord", "persoonsgegevens", "medische gegevens", "accountgegevens"),
}


def analyze_request(request: IntelligenceRequest) -> IntelligenceAnalysis:
    objective = request.objective.strip()
    normalized = objective.casefold()
    flags = [
        category
        for category, terms in _RISK_TERMS.items()
        if any(term in normalized for term in terms)
    ]

    if any(term in normalized for term in ("onderzoek", "analyseer", "vergelijk", "zoek uit")):
        intent = "research"
    elif any(term in normalized for term in ("bouw", "maak", "ontwikkel", "programme")):
        intent = "creation"
    elif any(term in normalized for term in ("plan", "organiseer", "schema")):
        intent = "planning"
    else:
        intent = "general"

    requires_approval = bool(flags)
    risk_level = "high" if len(flags) > 1 or any(
        flag in flags for flag in ("financial", "destructive", "privileged")
    ) else ("medium" if requires_approval else "low")

    steps = [
        "Doel en context valideren",
        "Benodigde informatie en afhankelijkheden identificeren",
        "Een uitvoerbaar voorstel opstellen",
        "Resultaat toetsen aan beleid en kwaliteitscriteria",
    ]
    if requires_approval:
        steps.insert(2, "Menselijke goedkeuring vragen vóór een risicovolle vervolgstap")

    return IntelligenceAnalysis(
        intent=intent,
        summary=f"Doel ontvangen: {objective}",
        risk_level=risk_level,
        risk_flags=flags,
        requires_human_approval=requires_approval,
        proposed_steps=steps,
        execution_status="not_executed",
        engine="rules-v1",
    )
