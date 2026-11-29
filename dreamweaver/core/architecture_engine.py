"""Architecture engine — the design pipeline.

Objective -> requirements (deterministic extraction, ALIR hints as
INFERRED) -> reuse analysis (registry) -> architecture (reasoned,
planned) -> validation. ALIR is never on the critical path: if the
model is unavailable, the deterministic pipeline runs unchanged.
"""

from ..integrations.alir_client import ALIRClient, ALIRRequest
from ..integrations.registry import list_capabilities, list_projects
from ..intelligence.consolidation_engine import analyze_reuse
from ..intelligence.requirement_analyzer import extract_requirements
from ..planning.system_designer import design_system
from ..verification.architecture_validator import validate_architecture
from ..verification.dependency_validator import validate_dependencies


def run_design_pipeline(session, objective: str, project_id: str,
                        alir: ALIRClient, correlation_id: str) -> dict:
    """Run the full deterministic design pipeline. Returns the design
    payload (requirements, reuse analysis, architecture). Raises
    ValueError on an invalid objective."""
    if not objective or not objective.strip():
        raise ValueError("objective must be a non-empty string")

    # ALIR interpretation assist (optional, never critical path).
    alir_hints: list[dict] = []
    alir_status = "UNAVAILABLE"
    try:
        response = alir.generate(
            ALIRRequest(
                provider_id="foundation-models",
                task="extract-requirements",
                input={"text": objective},
                deterministic_fallback=True,
            ),
            correlation_id=correlation_id,
        )
        alir_status = response.status
        if response.status == "OK":
            alir_hints = response.output.get("hints", [])
    except Exception:
        # Model failure must never break deterministic design.
        alir_status = "ERROR"

    requirements = extract_requirements(objective, alir_hints=alir_hints)
    reuse_analysis = analyze_reuse(session, objective, requirements)
    architecture = design_system(requirements, reuse_analysis, project_id)

    return {
        "requirements": requirements,
        "reuse_analysis": reuse_analysis,
        "architecture": architecture,
        "alir_status": alir_status,
        "alir_note": "ALIR assisted interpretation only; all design decisions "
                     "are deterministic. Inference labelled INFERRED.",
    }


def run_validation(session, architecture: dict) -> dict:
    """Deterministic validation: scored criteria + dependency checks."""
    scored = validate_architecture(architecture)
    registered = {p["project_id"] for p in list_projects(session)}
    deps = validate_dependencies(architecture, registered)
    return {
        "scored": scored,
        "dependencies": deps,
        "passed": scored["passed"] and deps["valid"],
    }


def build_handoff_package(design: dict, validation: dict | None) -> dict:
    """Versioned implementation package for Ralph5Ultra. Proposal only:
    it authorizes nothing and deploys nothing."""
    arch = design["architecture"]
    return {
        "design_id": design["design_id"],
        "project_id": design["project_id"],
        "architecture_version": "1.0.0",
        "requirements": design["requirements"],
        "modules": arch["modules"],
        "dependencies": arch["dependency_graph"],
        "database_schema": arch["database_schema"],
        "api_contract": arch["api_contract"],
        "acceptance_tests": design["requirements"]["acceptance_criteria"],
        "protected_boundaries": arch["security_boundaries"],
        "governance_requirements": design["requirements"]["governance"],
        "reuse_analysis": design["reuse_analysis"],
        "validation": validation,
        "validation_passed": bool(validation and validation["passed"]),
        "status": "PROPOSAL",
        "authorization_required": True,
        "authorization_note": "Build requires a SAIL decision, a valid "
                              "capability lease, and recorded human approval. "
                              "This package grants none of them.",
    }
