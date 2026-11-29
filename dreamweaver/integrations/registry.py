"""Local project / capability registry — Dreamweaver's architectural
knowledge base (OFFLINE_FIRST_PROGRAM.md).

Seeded with the ten known ecosystem projects and their documented
capabilities. This registry is LOCAL and deterministic: it is the only
source of ecosystem knowledge Dreamweaver consults. Dreamweaver NEVER
invents integrations or capabilities — anything not in this registry
is UNKNOWN, not assumed.
"""

SEED_PROJECTS = [
    {
        "project_id": "synapse-ledger",
        "name": "Synapse Ledger",
        "responsibility": "Historical evidence: append-only hash-chained event ledger",
        "version": "1.1.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "ledger.append", "description": "Append a hash-chained event"},
            {"capability": "ledger.verify", "description": "Verify event hash and chain integrity"},
            {"capability": "ledger.query", "description": "Query recorded events by type or subject"},
            {"capability": "evidence.hash-chain", "description": "SHA-256 hash-chained evidence"},
        ],
    },
    {
        "project_id": "sail",
        "name": "SAIL",
        "responsibility": "Governance: sole authorization authority, capability leases",
        "version": "1.1.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "governance.authorize", "description": "Evaluate authorization requests deterministically"},
            {"capability": "governance.decision", "description": "Record APPROVED/DENIED/HOLD/ESCALATED decisions"},
            {"capability": "capability.lease", "description": "Issue and validate capability leases"},
        ],
    },
    {
        "project_id": "aegis",
        "name": "Aegis",
        "responsibility": "Security: findings, verification, remediation proposals (proposal-only)",
        "version": "1.0.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "security.scan", "description": "Scan a subject for security issues"},
            {"capability": "security.finding", "description": "Record a verified security finding"},
            {"capability": "security.remediation-proposal", "description": "Propose (never execute) remediation"},
        ],
    },
    {
        "project_id": "ralph5ultra",
        "name": "Ralph5Ultra",
        "responsibility": "Software construction: governed builds from approved packages",
        "version": "1.0.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "build.implement", "description": "Implement an approved implementation package"},
            {"capability": "build.test", "description": "Run build and regression tests"},
            {"capability": "build.critic", "description": "Critic review of a build against its contract"},
        ],
    },
    {
        "project_id": "oddkin",
        "name": "Oddkin",
        "responsibility": "Persistent memory: provenance-backed records, inference never as fact",
        "version": "1.0.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "memory.store", "description": "Store a provenance-backed memory record"},
            {"capability": "memory.retrieve", "description": "Retrieve memories by keyword and provenance"},
            {"capability": "memory.reason", "description": "Reason over stored memories with provenance"},
        ],
    },
    {
        "project_id": "dreamweaver",
        "name": "Dreamweaver",
        "responsibility": "Architecture intelligence: design recommendations, implementation packages",
        "version": "1.0.0",
        "status": "GENESIS",
        "capabilities": [
            {"capability": "design.architecture", "description": "Generate a validated system architecture"},
            {"capability": "design.requirements", "description": "Extract structured requirements from an objective"},
            {"capability": "design.handoff", "description": "Produce a versioned implementation package (proposal)"},
        ],
    },
    {
        "project_id": "manus-prime",
        "name": "Manus Prime",
        "responsibility": "Master orchestration: coordinates agents and workflows (does not govern)",
        "version": "1.0.0",
        "status": "PLANNED",
        "capabilities": [
            {"capability": "orchestration.workflow", "description": "Execute deterministic workflow graphs"},
            {"capability": "orchestration.dispatch", "description": "Dispatch tasks to registered agents"},
        ],
    },
    {
        "project_id": "playos",
        "name": "PlayOS",
        "responsibility": "Isolated execution and simulation: sandboxed testing of software and workflows",
        "version": "1.0.0",
        "status": "PLANNED",
        "capabilities": [
            {"capability": "execution.sandbox", "description": "Run code in an isolated sandbox"},
            {"capability": "execution.simulate", "description": "Simulate failures and degraded services"},
            {"capability": "execution.test", "description": "Execute tests and report evidence"},
        ],
    },
    {
        "project_id": "agriforge",
        "name": "AgriForge",
        "responsibility": "Agricultural operations: crop planning, monitoring, recommendations (recommendation-only)",
        "version": "1.0.0",
        "status": "PLANNED",
        "capabilities": [
            {"capability": "agriculture.crop-planning", "description": "Plan crops per field and season"},
            {"capability": "agriculture.irrigation-recommendation", "description": "Recommend irrigation schedules"},
            {"capability": "agriculture.yield-estimate", "description": "Estimate yields from observations"},
        ],
    },
    {
        "project_id": "ace",
        "name": "ACE",
        "responsibility": "Autonomous Capability Exchange: capability discovery, reputation, simulated economy",
        "version": "1.0.0",
        "status": "PLANNED",
        "capabilities": [
            {"capability": "capability.register", "description": "Register a reusable capability"},
            {"capability": "capability.discover", "description": "Discover capabilities by keyword and compatibility"},
            {"capability": "capability.reputation", "description": "Evidence-backed reputation scoring"},
            {"capability": "economy.simulated-credits", "description": "Simulated internal credits (no monetary value)"},
        ],
    },
]

# Keyword -> capability mapping used by the capability mapper.
# Deterministic, registry-driven: a keyword only maps to a capability
# that is actually registered above.
CAPABILITY_KEYWORDS = {
    "ledger": "ledger.append",
    "evidence": "evidence.hash-chain",
    "record": "ledger.append",
    "audit": "ledger.query",
    "authoriz": "governance.authorize",
    "govern": "governance.authorize",
    "permission": "governance.authorize",
    "lease": "capability.lease",
    "security": "security.scan",
    "vulnerab": "security.finding",
    "remediat": "security.remediation-proposal",
    "build": "build.implement",
    "implement": "build.implement",
    "test": "build.test",
    "memory": "memory.store",
    "remember": "memory.store",
    "recall": "memory.retrieve",
    "retriev": "memory.retrieve",
    "reason": "memory.reason",
    "orchestrat": "orchestration.workflow",
    "coordinat": "orchestration.workflow",
    "workflow": "orchestration.workflow",
    "sandbox": "execution.sandbox",
    "simulat": "execution.simulate",
    "isolated": "execution.sandbox",
    "farm": "agriculture.crop-planning",
    "crop": "agriculture.crop-planning",
    "irrigat": "agriculture.irrigation-recommendation",
    "yield": "agriculture.yield-estimate",
    "agricultur": "agriculture.crop-planning",
    "capabilit": "capability.register",
    "discover": "capability.discover",
    "reputation": "capability.reputation",
    "credit": "economy.simulated-credits",
    "marketplace": "capability.discover",
    "design": "design.architecture",
    "architect": "design.architecture",
    "requirement": "design.requirements",
}


def seed_registry(session) -> None:
    """Idempotently seed the local registry from SEED_PROJECTS."""
    from ..db import RegistryProject

    for project in SEED_PROJECTS:
        existing = session.query(RegistryProject).filter_by(
            project_id=project["project_id"]).first()
        if existing:
            continue
        session.add(RegistryProject(**project))
    session.commit()


def list_projects(session) -> list[dict]:
    from ..db import RegistryProject

    return [
        {
            "project_id": p.project_id,
            "name": p.name,
            "responsibility": p.responsibility,
            "version": p.version,
            "status": p.status,
            "capabilities": p.capabilities,
        }
        for p in session.query(RegistryProject).order_by(RegistryProject.project_id).all()
    ]


def list_capabilities(session) -> list[dict]:
    out = []
    for project in list_projects(session):
        for cap in project["capabilities"]:
            out.append({
                "capability": cap["capability"],
                "description": cap["description"],
                "provider_id": project["project_id"],
                "provider_name": project["name"],
            })
    return out


def lookup_capabilities(session, objective: str) -> list[dict]:
    """Deterministic keyword lookup: returns registered capabilities
    whose keyword appears in the objective, with a relevance score."""
    lowered = objective.lower()
    caps = {c["capability"]: c for c in list_capabilities(session)}
    hits: dict[str, dict] = {}
    for keyword, capability in CAPABILITY_KEYWORDS.items():
        if keyword in lowered and capability in caps:
            entry = dict(caps[capability])
            entry["relevance"] = hits.get(capability, {}).get("relevance", 0) + 1
            hits[capability] = entry
    return sorted(hits.values(), key=lambda h: -h["relevance"])
