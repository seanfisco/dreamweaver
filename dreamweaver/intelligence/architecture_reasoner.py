"""Architecture reasoner — deterministic design decisions.

Given structured requirements and the ecosystem registry, the reasoner
decides the module set, the technology stack, and the design rationale.
Every decision is a deterministic rule with a recorded reason; the
reasoner never invents a capability or an integration.
"""

STACK = {
    "language": "Python 3.12+",
    "backend": "FastAPI",
    "database": "SQLite (local-first) / PostgreSQL (hosted)",
    "offline": True,
}


def _module(name: str, responsibility: str, depends_on: list[str],
            source: str) -> dict:
    return {
        "name": name,
        "responsibility": responsibility,
        "depends_on": depends_on,
        "source": source,  # NEW | REUSE:<project> | EXTEND:<project>
    }


def reason_architecture(requirements: dict, reuse_analysis: dict) -> dict:
    """Decide modules, stack, and rationale deterministically."""
    reuse = {r["capability"]: r for r in reuse_analysis.get("recommendations", [])
             if r["recommendation"] in ("REUSE", "EXTEND")}
    modules: list[dict] = []

    # Core service module — always present.
    modules.append(_module("core", "Core domain logic and request handling", [], "NEW"))

    # Storage module — always present (local-first SQLite).
    modules.append(_module("storage", "Local SQLite persistence, hash-chained audit log",
                           ["core"], "NEW"))

    # API module — always present.
    modules.append(_module("api", "FastAPI HTTP interface, versioned endpoints",
                           ["core"], "NEW"))

    # Governance adapter — always present (SAIL authorizes).
    modules.append(_module("governance",
                           "SAIL adapter: authorization requests and lease checks (UNINTEGRATED in Genesis)",
                           ["core"], "NEW"))

    # Ledger adapter — always present (Synapse records evidence).
    modules.append(_module("ledger",
                           "Synapse adapter: evidence recording (UNINTEGRATED in Genesis)",
                           ["core"], "NEW"))

    # Reused capabilities become adapter modules, not re-implementations.
    for capability, rec in sorted(reuse.items()):
        target = rec["project_id"]
        modules.append(_module(
            f"adapter_{target.replace('-', '_')}",
            f"Adapter to {target} capability '{capability}' ({rec['recommendation']})",
            ["core"],
            f"{rec['recommendation']}:{target}",
        ))

    # Security module when security requirements exist.
    if requirements.get("security"):
        modules.append(_module("security", "Input validation, secret handling, audit",
                               ["core", "ledger"], "NEW"))

    # Intelligence module when the objective needs interpretation.
    if requirements.get("entities") or requirements.get("inferred_hints"):
        modules.append(_module("intelligence",
                               "ALIR-assisted interpretation (DeterministicProvider on this VM; "
                               "inference never presented as fact)",
                               ["core"], "NEW"))

    rationale = [
        "Local-first: SQLite + FastAPI, no remote services at runtime.",
        "SAIL is the sole governance authority; this design authorizes nothing itself.",
        "Synapse Ledger is the shared evidence foundation; the local audit log is a copy only.",
        "Reused capabilities are reached through adapters, never re-implemented.",
        "ALIR inference assists interpretation only; deterministic rules decide.",
    ]
    return {
        "stack": STACK,
        "modules": modules,
        "rationale": rationale,
        "decision_method": "deterministic-rule-based",
    }
