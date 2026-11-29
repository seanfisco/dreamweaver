"""Consolidation engine — reuse-before-rebuild analysis.

Compares a new objective against the local registry:
- REUSE: a registered capability already satisfies the need.
- EXTEND: a registered capability covers most of it; extend it.
- BUILD_NEW: no registered capability matches; a new module is justified.
- CONSOLIDATE: two proposed modules (or a proposed module and an
  existing capability) overlap and should be merged.

Never invents capabilities: every recommendation cites a registered
capability or states explicitly that none exists.
"""

from ..integrations.registry import lookup_capabilities


def analyze_reuse(session, objective: str, requirements: dict) -> dict:
    matches = lookup_capabilities(session, objective)
    recommendations: list[dict] = []
    for match in matches:
        # Relevance >= 2 keyword hits => strong match => REUSE.
        # A single hit => EXTEND (related, not a full match).
        recommendation = "REUSE" if match["relevance"] >= 2 else "EXTEND"
        recommendations.append({
            "capability": match["capability"],
            "project_id": match["provider_id"],
            "provider_name": match["provider_name"],
            "description": match["description"],
            "relevance": match["relevance"],
            "recommendation": recommendation,
            "reason": (f"Registered capability '{match['capability']}' from "
                       f"{match['provider_name']} already covers this need; "
                       f"reuse it through an adapter instead of rebuilding."),
        })

    duplicates = _find_duplicates(objective, requirements, matches)
    return {
        "matches": matches,
        "recommendations": recommendations,
        "duplicates": duplicates,
        "reuse_before_rebuild": True,
        "note": "Capabilities not in the local registry are UNKNOWN, never assumed.",
    }


def _find_duplicates(objective: str, requirements: dict, matches: list[dict]) -> list[dict]:
    """Detect overlap: the objective asks for something twice in
    different words, or a proposed entity duplicates a registered
    capability's domain."""
    duplicates = []
    lowered = objective.lower()
    # Same capability matched through two different keywords is one
    # capability, not a duplicate — but two DISTINCT registered
    # capabilities covering the same domain noun are a consolidation
    # opportunity.
    by_domain: dict[str, list[str]] = {}
    domain_words = {"memory": ["memory.store", "memory.retrieve", "memory.reason"],
                    "ledger": ["ledger.append", "ledger.verify", "ledger.query"],
                    "governance": ["governance.authorize", "governance.decision"]}
    caps = {m["capability"] for m in matches}
    for domain, domain_caps in domain_words.items():
        present = [c for c in domain_caps if c in caps]
        if domain in lowered and len(present) > 1:
            duplicates.append({
                "domain": domain,
                "capabilities": present,
                "recommendation": "CONSOLIDATE",
                "reason": f"Multiple capabilities in the '{domain}' domain match this "
                          "objective; consolidate behind one adapter rather than "
                          "building parallel implementations.",
            })
    return duplicates
