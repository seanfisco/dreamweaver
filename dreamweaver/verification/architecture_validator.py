"""Architecture validator — scored design evaluation.

Evaluates a proposed architecture against seven transparent criteria.
Each criterion is a deterministic rule with a recorded reason and a
0-10 score; the overall score is the mean. A design PASSES at >= 6.0.
No criterion is scored by a model: ALIR output is never a validation
input.
"""

CRITERIA = ["simplicity", "scalability", "security", "maintainability",
            "determinism", "auditability", "governance_compatibility"]
PASS_THRESHOLD = 6.0


def _score_simplicity(arch: dict) -> tuple[float, str]:
    n = len(arch["modules"])
    if n <= 5:
        return 10.0, f"{n} modules: small, focused design."
    if n <= 8:
        return 8.0, f"{n} modules: manageable."
    if n <= 12:
        return 5.0, f"{n} modules: large; consider consolidation."
    return 3.0, f"{n} modules: too many; consolidation required."


def _score_scalability(arch: dict) -> tuple[float, str]:
    topo = arch["deployment_topology"]
    if topo.get("external_dependencies"):
        return 5.0, "External runtime dependencies limit horizontal scaling."
    return 8.0, "Local-first, stateless service modules; scale by replication."


def _score_security(arch: dict) -> tuple[float, str]:
    boundaries = arch["security_boundaries"]
    protected = sum(1 for b in boundaries if b.get("protected"))
    if protected >= 4:
        return 9.0, f"{protected} protected security boundaries defined."
    return 5.0, f"Only {protected} protected boundaries; more required."


def _score_maintainability(arch: dict) -> tuple[float, str]:
    modules = arch["modules"]
    documented = sum(1 for m in modules if m.get("responsibility"))
    ratio = documented / max(len(modules), 1)
    return round(10 * ratio, 1), f"{documented}/{len(modules)} modules carry a responsibility statement."


def _score_determinism(arch: dict) -> tuple[float, str]:
    topo = arch["deployment_topology"]
    if topo.get("external_dependencies"):
        return 4.0, "External dependencies make behaviour non-deterministic."
    if topo.get("network") not in ("none required at runtime", "none"):
        return 6.0, "Runtime network use weakens determinism."
    return 10.0, "No external services, no runtime network: fully deterministic."


def _score_auditability(arch: dict) -> tuple[float, str]:
    tables = arch["database_schema"]["tables"]
    if "audit_log" in tables:
        return 10.0, "Hash-chained local audit log present; Synapse is the shared record when integrated."
    return 2.0, "No audit log in the schema."


def _score_governance(arch: dict) -> tuple[float, str]:
    names = {m["name"] for m in arch["modules"]}
    if "governance" in names and "ledger" in names:
        return 10.0, "SAIL governance adapter and Synapse ledger adapter both present."
    return 3.0, "Missing governance or ledger adapter: privileged operations cannot be authorized or recorded."


_SCORERS = {
    "simplicity": _score_simplicity,
    "scalability": _score_scalability,
    "security": _score_security,
    "maintainability": _score_maintainability,
    "determinism": _score_determinism,
    "auditability": _score_auditability,
    "governance_compatibility": _score_governance,
}


def validate_architecture(arch: dict) -> dict:
    scores = {}
    for criterion in CRITERIA:
        score, reason = _SCORERS[criterion](arch)
        scores[criterion] = {"score": score, "reason": reason}
    overall = round(sum(s["score"] for s in scores.values()) / len(scores), 2)
    return {
        "criteria": scores,
        "overall_score": overall,
        "pass_threshold": PASS_THRESHOLD,
        "passed": overall >= PASS_THRESHOLD,
        "method": "deterministic-rule-based",
        "note": "No model output was used in scoring.",
    }
