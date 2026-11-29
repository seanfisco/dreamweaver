"""Validation tests: scored criteria and dependency validation."""

from dreamweaver.intelligence.requirement_analyzer import extract_requirements
from dreamweaver.planning.system_designer import design_system
from dreamweaver.verification.architecture_validator import validate_architecture
from dreamweaver.verification.dependency_validator import validate_dependencies
from dreamweaver.intelligence.consolidation_engine import analyze_reuse


def _arch(db_session, objective="Build a farm system that tracks fields and encrypts records."):
    reqs = extract_requirements(objective)
    reuse = analyze_reuse(db_session, objective, reqs)
    return design_system(reqs, reuse, "NEW-PROJECT")


def test_scored_report_has_all_seven_criteria(db_session):
    report = validate_architecture(_arch(db_session))
    expected = {"simplicity", "scalability", "security", "maintainability",
                "determinism", "auditability", "governance_compatibility"}
    assert set(report["criteria"]) == expected
    for criterion, entry in report["criteria"].items():
        assert 0.0 <= entry["score"] <= 10.0
        assert entry["reason"], f"{criterion} must carry a transparent reason"


def test_scored_report_overall_is_mean(db_session):
    report = validate_architecture(_arch(db_session))
    mean = sum(e["score"] for e in report["criteria"].values()) / 7
    assert report["overall_score"] == round(mean, 2)


def test_valid_design_passes(db_session):
    report = validate_architecture(_arch(db_session))
    assert report["passed"] is True
    assert report["overall_score"] >= report["pass_threshold"]


def test_determinism_score_drops_with_external_dependencies(db_session):
    arch = _arch(db_session)
    arch["deployment_topology"]["external_dependencies"] = ["remote-model-api"]
    report = validate_architecture(arch)
    assert report["criteria"]["determinism"]["score"] < 10.0


def test_governance_score_drops_without_adapters(db_session):
    arch = _arch(db_session)
    arch["modules"] = [m for m in arch["modules"] if m["name"] not in ("governance", "ledger")]
    report = validate_architecture(arch)
    assert report["criteria"]["governance_compatibility"]["score"] < 5.0


def test_dependency_validation_accepts_valid_architecture(db_session):
    arch = _arch(db_session)
    result = validate_dependencies(arch, {"synapse-ledger", "sail", "aegis", "ralph5ultra",
                                          "oddkin", "dreamweaver", "manus-prime", "playos",
                                          "agriforge", "ace"})
    assert result["valid"] is True
    assert result["errors"] == []


def test_dependency_validation_rejects_unregistered_adapter(db_session):
    arch = _arch(db_session)
    arch["modules"].append({
        "name": "adapter_ghost_service",
        "responsibility": "Adapter to a service that does not exist.",
        "depends_on": ["core"],
        "source": "REUSE:ghost-service",
    })
    result = validate_dependencies(arch, {"synapse-ledger", "sail"})
    assert result["valid"] is False
    assert any("ghost-service" in e for e in result["errors"])


def test_dependency_validation_rejects_cycle(db_session):
    arch = _arch(db_session)
    arch["modules"].append({"name": "loop_a", "responsibility": "x",
                            "depends_on": ["loop_b"], "source": "NEW"})
    arch["modules"].append({"name": "loop_b", "responsibility": "x",
                            "depends_on": ["loop_a"], "source": "NEW"})
    result = validate_dependencies(arch, {"synapse-ledger"})
    assert result["valid"] is False
    assert result["cycle_nodes"]


def test_validation_is_deterministic(db_session):
    arch = _arch(db_session)
    assert validate_architecture(arch) == validate_architecture(arch)
