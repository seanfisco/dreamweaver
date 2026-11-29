"""Capability mapper — map an objective to registered capabilities.

Thin wrapper over the local registry lookup (integrations/registry.py).
The mapper only reports capabilities that are actually registered;
an unmapped need is reported as a GAP, never filled in with an
invented capability.
"""

from ..integrations.registry import list_capabilities, lookup_capabilities


def map_capabilities(session, objective: str) -> dict:
    matches = lookup_capabilities(session, objective)
    registered = {c["capability"] for c in list_capabilities(session)}
    return {
        "objective": objective,
        "matched_capabilities": matches,
        "registered_capability_count": len(registered),
        "gaps": _gaps(objective, matches),
    }


def _gaps(objective: str, matches: list[dict]) -> list[dict]:
    """Needs implied by the objective with no registered capability.
    Gaps are reported, not invented — a gap means 'no ecosystem
    capability exists yet; a new module is justified'."""
    lowered = objective.lower()
    matched = {m["capability"] for m in matches}
    gaps = []
    need_keywords = {
        "payment": "No registered capability covers payments.",
        "email": "No registered capability covers email.",
        "sms": "No registered capability covers SMS.",
        "maps": "No registered capability covers mapping/geolocation.",
        "video": "No registered capability covers video processing.",
    }
    for keyword, reason in need_keywords.items():
        if keyword in lowered and not any(keyword in c for c in matched):
            gaps.append({"need": keyword, "reason": reason, "status": "GAP"})
    return gaps
