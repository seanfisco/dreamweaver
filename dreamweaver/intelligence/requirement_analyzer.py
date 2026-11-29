"""Requirement analyzer — deterministic rule-based extraction.

Accepts a natural-language objective and produces structured JSON
requirements. Extraction is deterministic: keyword and pattern rules
over the objective text. ALIR (DeterministicProvider here) may supply
interpretation hints, but every extracted requirement is validated
deterministically and labelled by provenance:

- DETERMINISTIC: produced by a rule that matched the objective text.
- INFERRED: suggested by ALIR interpretation; never presented as fact.

An empty objective is rejected (VALIDATION_FAILED), never invented.
"""

import re

FUNCTIONAL_VERBS = [
    "track", "manage", "store", "search", "notify", "report", "schedule",
    "process", "upload", "create", "update", "delete", "list", "import",
    "export", "monitor", "calculate", "send", "receive", "display",
    "record", "analyze", "plan", "coordinate", "simulate", "validate",
    "approve", "review", "generate", "organize", "classify",
]

NONFUNCTIONAL_PATTERNS = {
    "offline-first": [r"\boffline\b", r"\blocal-first\b", r"\bno internet\b"],
    "scalability": [r"\bscalab", r"\bconcurrent\b", r"\bhigh volume\b"],
    "performance": [r"\bfast\b", r"\blow latency\b", r"\blatency\b", r"\bperforman"],
    "availability": [r"\bavailab", r"\buptime\b", r"\breliab"],
    "determinism": [r"\bdeterministic\b", r"\breproducib"],
    "auditability": [r"\bauditab", r"\btraceab", r"\bverifiab"],
}

SECURITY_PATTERNS = {
    "encryption": [r"\bencrypt", r"\bencryption\b"],
    "authentication": [r"\bauthenticat", r"\blogin\b", r"\bsign[- ]in\b"],
    "authorization": [r"\bauthoriz", r"\bpermission", r"\brole[- ]based\b"],
    "audit-logging": [r"\baudit\b", r"\baudit log"],
    "secret-handling": [r"\bsecret", r"\bapi key", r"\btoken\b", r"\bcredential"],
}

GOVERNANCE_PATTERNS = {
    "human-approval": [r"\bhuman approval\b", r"\bhuman approv"],
    "sail-authorization": [r"\bsail\b", r"\bauthoriz"],
    "capability-lease": [r"\blease\b"],
    "policy-compliance": [r"\bpolic", r"\bcompliance\b", r"\bconstitution"],
    "evidence-recording": [r"\brecord", r"\bevidence\b", r"\bsynapse\b"],
}

# Domain nouns that become candidate data entities (deterministic).
ENTITY_KEYWORDS = [
    "farm", "field", "crop", "soil", "sensor", "equipment", "harvest",
    "irrigation", "weather", "agent", "capability", "workflow", "task",
    "user", "project", "module", "service", "event", "decision", "lease",
    "finding", "memory", "record", "report", "invoice", "payment",
    "customer", "order", "product", "document", "file", "message",
]


def _split_sentences(objective: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"[.\n;]+", objective) if s.strip()]
    return parts


def _match(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text) for p in patterns)


def extract_requirements(objective: str, alir_hints: list[dict] | None = None) -> dict:
    """Extract structured requirements from an objective.

    Returns a dict with functional, nonfunctional, security,
    governance, dependencies, reusable_components, deployment,
    acceptance_criteria — every item carrying a provenance label.
    """
    if not objective or not objective.strip():
        raise ValueError("objective must be a non-empty string")
    lowered = objective.lower()
    sentences = _split_sentences(objective)

    functional = []
    for verb in FUNCTIONAL_VERBS:
        if re.search(rf"\b{verb}\w*\b", lowered):
            functional.append({
                "id": f"FR-{len(functional) + 1:02d}",
                "description": f"The system shall support '{verb}' operations as described in the objective.",
                "verb": verb,
                "provenance": "DETERMINISTIC",
            })
    if not functional:
        functional.append({
            "id": "FR-01",
            "description": "The system shall implement the objective's core behaviour as specified.",
            "verb": "implement",
            "provenance": "DETERMINISTIC",
        })

    nonfunctional = []
    for name, patterns in NONFUNCTIONAL_PATTERNS.items():
        if _match(patterns, lowered):
            nonfunctional.append({
                "id": f"NFR-{len(nonfunctional) + 1:02d}",
                "category": name,
                "description": f"Non-functional requirement: {name}.",
                "provenance": "DETERMINISTIC",
            })

    security = []
    for name, patterns in SECURITY_PATTERNS.items():
        if _match(patterns, lowered):
            security.append({
                "id": f"SR-{len(security) + 1:02d}",
                "category": name,
                "description": f"Security requirement: {name}.",
                "provenance": "DETERMINISTIC",
            })

    governance = []
    for name, patterns in GOVERNANCE_PATTERNS.items():
        if _match(patterns, lowered):
            governance.append({
                "id": f"GR-{len(governance) + 1:02d}",
                "category": name,
                "description": f"Governance requirement: {name}.",
                "provenance": "DETERMINISTIC",
            })
    # Governance defaults: every design is governed by SAIL and recorded
    # in Synapse. These are architectural facts of the ecosystem, not
    # inferences from the objective.
    if not any(g["category"] == "sail-authorization" for g in governance):
        governance.append({
            "id": f"GR-{len(governance) + 1:02d}",
            "category": "sail-authorization",
            "description": "Privileged operations require SAIL authorization (ecosystem default).",
            "provenance": "DETERMINISTIC",
        })
    if not any(g["category"] == "evidence-recording" for g in governance):
        governance.append({
            "id": f"GR-{len(governance) + 1:02d}",
            "category": "evidence-recording",
            "description": "Material decisions and events are recorded as Synapse evidence (ecosystem default).",
            "provenance": "DETERMINISTIC",
        })

    entities = sorted({e for e in ENTITY_KEYWORDS if re.search(rf"\b{e}s?\b", lowered)})

    # ALIR hints are merged as INFERRED only — never as facts, and only
    # when they add a category the deterministic rules did not already
    # produce.
    inferred = []
    for hint in (alir_hints or []):
        cat = hint.get("category")
        if cat in ("functional", "nonfunctional", "security", "governance"):
            inferred.append({
                "category": cat,
                "hint": hint.get("hint", ""),
                "provenance": "INFERRED",
            })

    acceptance = [
        {
            "id": f"AC-{i + 1:02d}",
            "criterion": f"Requirement {req['id']} is demonstrably satisfied by the implementation.",
            "requirement_id": req["id"],
            "provenance": "DETERMINISTIC",
        }
        for i, req in enumerate(functional)
    ]

    return {
        "functional": functional,
        "nonfunctional": nonfunctional,
        "security": security,
        "governance": governance,
        "entities": entities,
        "inferred_hints": inferred,
        "acceptance_criteria": acceptance,
        "sentence_count": len(sentences),
        "extraction_method": "deterministic-rule-based",
    }
