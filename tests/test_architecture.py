"""Architecture, dependency, planning, and schema tests."""

import pytest

from dreamweaver.intelligence.architecture_reasoner import reason_architecture
from dreamweaver.intelligence.dependency_analyzer import (
    analyze_dependencies,
    topological_order,
)
from dreamweaver.intelligence.requirement_analyzer import extract_requirements
from dreamweaver.planning.api_designer import design_api
from dreamweaver.planning.implementation_planner import plan_implementation
from dreamweaver.planning.module_planner import plan_modules
from dreamweaver.planning.system_designer import design_system


def _sample_reqs():
    return extract_requirements(
        "Build a farm system that tracks fields and crops, monitors soil, "
        "and encrypts audit records. Human approval required.")


def test_reasoner_always_includes_governance_and_ledger():
    arch = reason_architecture(_sample_reqs(), {"recommendations": []})
    names = {m["name"] for m in arch["modules"]}
    assert "governance" in names
    assert "ledger" in names
    assert "core" in names
    assert "storage" in names
    assert "api" in names


def test_reasoner_adds_security_module_when_needed():
    arch = reason_architecture(_sample_reqs(), {"recommendations": []})
    assert "security" in {m["name"] for m in arch["modules"]}


def test_reasoner_reuses_instead_of_rebuilding(db_session):
    from dreamweaver.intelligence.consolidation_engine import analyze_reuse
    reqs = extract_requirements(
        "Build an agent memory subsystem that stores memories and retrieves them.")
    reuse = analyze_reuse(db_session, "memory subsystem stores and retrieves memories", reqs)
    arch = reason_architecture(reqs, reuse)
    sources = {m["source"] for m in arch["modules"]}
    assert any(s.startswith(("REUSE:", "EXTEND:")) for s in sources)
    # No module re-implements memory itself.
    assert "memory" not in {m["name"] for m in arch["modules"]}


def test_topological_order_is_deterministic():
    modules = [
        {"name": "api", "depends_on": ["core"]},
        {"name": "core", "depends_on": []},
        {"name": "storage", "depends_on": ["core"]},
    ]
    order1, cycle1 = topological_order(modules)
    order2, cycle2 = topological_order(modules)
    assert order1 == order2
    assert not cycle1
    assert order1.index("core") < order1.index("api")
    assert order1.index("core") < order1.index("storage")


def test_cycle_detection():
    modules = [
        {"name": "a", "depends_on": ["b"]},
        {"name": "b", "depends_on": ["a"]},
    ]
    order, cycle = topological_order(modules)
    assert cycle == ["a", "b"]
    analysis = analyze_dependencies(modules)
    assert analysis["has_cycle"] is True
    assert analysis["valid"] is False


def test_missing_dependency_detection():
    modules = [{"name": "api", "depends_on": ["nonexistent"]}]
    analysis = analyze_dependencies(modules)
    assert "nonexistent" in analysis["missing_dependencies"]
    assert analysis["valid"] is False


def test_module_planner_rejects_invalid_plan():
    modules = [{"name": "a", "responsibility": "x", "depends_on": ["ghost"], "source": "NEW"}]
    with pytest.raises(ValueError):
        plan_modules(modules, {})


def test_system_designer_produces_complete_architecture(db_session):
    from dreamweaver.intelligence.consolidation_engine import analyze_reuse
    reqs = _sample_reqs()
    reuse = analyze_reuse(db_session, "farm system tracks fields crops soil", reqs)
    arch = design_system(reqs, reuse, "NEW-PROJECT")
    assert arch["architecture_version"] == "1.0.0"
    assert arch["stack"]["offline"] is True
    assert arch["modules"]
    assert arch["dependency_graph"]["valid"] is True
    assert "audit_log" in arch["database_schema"]["tables"]
    # Entities become tables.
    assert "farms" in arch["database_schema"]["tables"]
    assert "fields" in arch["database_schema"]["tables"]
    assert arch["api_contract"]["endpoints"]
    assert arch["security_boundaries"]
    assert all(b["protected"] for b in arch["security_boundaries"])
    assert arch["deployment_topology"]["external_dependencies"] == []
    assert arch["implementation_plan"]["steps"]


def test_api_contract_endpoints_reference_existing_modules(db_session):
    from dreamweaver.intelligence.consolidation_engine import analyze_reuse
    reqs = _sample_reqs()
    reuse = analyze_reuse(db_session, "farm system", reqs)
    arch = design_system(reqs, reuse, "NEW-PROJECT")
    names = {m["name"] for m in arch["modules"]}
    for ep in arch["api_contract"]["endpoints"]:
        assert ep["module"] in names, f"endpoint {ep['path']} references missing module"


def test_implementation_plan_follows_topological_order(db_session):
    from dreamweaver.intelligence.consolidation_engine import analyze_reuse
    reqs = _sample_reqs()
    reuse = analyze_reuse(db_session, "farm system", reqs)
    arch = design_system(reqs, reuse, "NEW-PROJECT")
    plan = plan_implementation(arch["modules"], arch["dependency_graph"])
    assert plan["build_order"] == arch["dependency_graph"]["topological_order"]
    assert "Proposal only" in plan["handoff_note"]
