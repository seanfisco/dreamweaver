"""System designer — assemble the full system architecture document.

Combines requirements, reuse analysis, module reasoning, dependency
analysis, database schema, API contract, data flow, security
boundaries, and deployment topology into one structured, validated
architecture. All inputs are deterministic; ALIR output is never a
design input unless validated and labelled INFERRED.
"""

from ..intelligence.architecture_reasoner import reason_architecture
from ..intelligence.dependency_analyzer import analyze_dependencies
from .api_designer import design_api
from .implementation_planner import plan_implementation
from .module_planner import plan_modules


def design_system(requirements: dict, reuse_analysis: dict,
                  project_id: str) -> dict:
    reasoning = reason_architecture(requirements, reuse_analysis)
    modules = plan_modules(reasoning["modules"], requirements)
    dependencies = analyze_dependencies(modules)
    database_schema = _design_schema(requirements)
    api_contract = design_api(modules, requirements)
    implementation = plan_implementation(modules, dependencies)

    return {
        "project_id": project_id,
        "architecture_version": "1.0.0",
        "stack": reasoning["stack"],
        "modules": modules,
        "module_hierarchy": _hierarchy(modules),
        "dependency_graph": dependencies,
        "database_schema": database_schema,
        "api_contract": api_contract,
        "data_flow": _data_flow(modules),
        "security_boundaries": _security_boundaries(requirements),
        "deployment_topology": _deployment_topology(),
        "implementation_plan": implementation,
        "rationale": reasoning["rationale"],
    }


def _hierarchy(modules: list[dict]) -> dict:
    """Module tree: a module is a child of the first module it depends on."""
    tree: dict[str, list[str]] = {}
    for m in modules:
        parent = m["depends_on"][0] if m["depends_on"] else None
        tree.setdefault(parent or "root", []).append(m["name"])
    return tree


def _design_schema(requirements: dict) -> dict:
    tables: dict[str, dict] = {
        "audit_log": {
            "columns": {
                "id": "INTEGER PRIMARY KEY",
                "event_id": "TEXT UNIQUE NOT NULL",
                "event_type": "TEXT NOT NULL",
                "actor_id": "TEXT NOT NULL",
                "subject_id": "TEXT NOT NULL",
                "evidence_reference": "TEXT",
                "previous_hash": "TEXT NOT NULL",
                "event_hash": "TEXT NOT NULL",
                "created_at": "TEXT NOT NULL",
            },
            "notes": "Append-only, hash-chained local audit log (CONTRACTS.md section 5).",
        }
    }
    for entity in requirements.get("entities", []):
        table = entity.lower().rstrip("s") + "s"
        tables[table] = {
            "columns": {
                "id": "INTEGER PRIMARY KEY",
                "entity_id": "TEXT UNIQUE NOT NULL",
                "name": "TEXT",
                "data": "TEXT",  # JSON payload
                "created_at": "TEXT NOT NULL",
                "updated_at": "TEXT NOT NULL",
            },
            "notes": f"Entity derived deterministically from objective keyword '{entity}'.",
        }
    return {"tables": tables, "engine": "SQLite (local-first)"}


def _data_flow(modules: list[dict]) -> list[dict]:
    names = [m["name"] for m in modules]
    flow = [{"stage": "input", "component": "api",
             "description": "Requests arrive at the FastAPI interface."}]
    if "intelligence" in names:
        flow.append({"stage": "interpret", "component": "intelligence",
                     "description": "ALIR-assisted interpretation (INFERRED, never fact)."})
    flow.append({"stage": "decide", "component": "core",
                 "description": "Deterministic business logic decides."})
    if "governance" in names:
        flow.append({"stage": "authorize", "component": "governance",
                     "description": "SAIL authorization required for privileged operations."})
    flow.append({"stage": "persist", "component": "storage",
                 "description": "Local SQLite persistence."})
    if "ledger" in names:
        flow.append({"stage": "record", "component": "ledger",
                     "description": "Evidence recorded in Synapse Ledger (UNINTEGRATED in Genesis)."})
    return flow


def _security_boundaries(requirements: dict) -> list[dict]:
    boundaries = [
        {"boundary": "governance",
         "description": "Only SAIL authorizes; this service never authorizes itself.",
         "protected": True},
        {"boundary": "evidence",
         "description": "Only Synapse Ledger is the shared evidence foundation.",
         "protected": True},
        {"boundary": "network",
         "description": "No outbound network access at runtime (offline-first).",
         "protected": True},
        {"boundary": "secrets",
         "description": "No secrets in code, payloads, or logs; environment configuration only.",
         "protected": True},
    ]
    if requirements.get("security"):
        boundaries.append({
            "boundary": "data",
            "description": "Security requirements from the objective: "
                           + ", ".join(s["category"] for s in requirements["security"]),
            "protected": True,
        })
    return boundaries


def _deployment_topology() -> dict:
    return {
        "mode": "local-first",
        "host": "single local host (desktop) or on-device runtime",
        "services": ["fastapi application", "sqlite database"],
        "external_dependencies": [],
        "network": "none required at runtime",
        "notes": "Internet is an optional capability, never a dependency.",
    }
