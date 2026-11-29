"""Discovery, capability mapping, and consolidation tests."""

import os

from dreamweaver.discovery.capability_mapper import map_capabilities
from dreamweaver.discovery.component_detector import detect_components
from dreamweaver.discovery.repository_analyzer import analyze_repository
from dreamweaver.intelligence.consolidation_engine import analyze_reuse
from dreamweaver.intelligence.requirement_analyzer import extract_requirements


def test_repository_analyzer_reads_local_project():
    result = analyze_repository(os.path.join(os.path.dirname(__file__), "..", "dreamweaver"))
    assert result["exists"] is True
    assert result["python_files"] > 10
    assert result["analysis_method"] == "deterministic-read-only"


def test_repository_analyzer_missing_dir():
    result = analyze_repository("/nonexistent/path/xyz")
    assert result["exists"] is False


def test_component_detector_finds_classes_and_routes():
    result = detect_components(os.path.join(os.path.dirname(__file__), "..", "dreamweaver", "integrations"))
    assert result["exists"] is True
    names = {c["name"] for c in result["components"]}
    assert "ALIRClient" in names
    assert all(c["provenance"] == "DETERMINISTIC" for c in result["components"])


def test_capability_mapper_matches_memory_to_oddkin(db_session):
    result = map_capabilities(db_session, "agent memory subsystem stores and retrieves memories")
    caps = {m["capability"] for m in result["matched_capabilities"]}
    assert "memory.store" in caps
    assert "memory.retrieve" in caps


def test_capability_mapper_reports_gaps_not_inventions(db_session):
    result = map_capabilities(db_session, "send payment invoices by email")
    # Email and payment are not registered capabilities: reported as gaps.
    gap_needs = {g["need"] for g in result["gaps"]}
    assert "email" in gap_needs or "payment" in gap_needs
    # Nothing invented: every matched capability is actually registered.
    from dreamweaver.integrations.registry import list_capabilities
    registered = {c["capability"] for c in list_capabilities(db_session)}
    for m in result["matched_capabilities"]:
        assert m["capability"] in registered


def test_reuse_before_rebuild_memory(db_session):
    reqs = extract_requirements("Build an agent memory subsystem.")
    reuse = analyze_reuse(db_session,
                          "agent memory subsystem that stores and retrieves memories",
                          reqs)
    recs = {r["capability"]: r for r in reuse["recommendations"]}
    assert "memory.store" in recs
    assert recs["memory.store"]["recommendation"] in ("REUSE", "EXTEND")
    assert recs["memory.store"]["project_id"] == "oddkin"


def test_reuse_before_rebuild_ledger(db_session):
    reqs = extract_requirements("Record evidence in an append-only ledger.")
    reuse = analyze_reuse(db_session, "record evidence in ledger with hash chain", reqs)
    recs = {r["capability"]: r for r in reuse["recommendations"]}
    assert "ledger.append" in recs
    assert recs["ledger.append"]["project_id"] == "synapse-ledger"


def test_no_match_means_build_new(db_session):
    reqs = extract_requirements("Send payment invoices by email.")
    reuse = analyze_reuse(db_session, "send payment invoices by email", reqs)
    # No registered capability matches payments; no false REUSE.
    assert not any(r["recommendation"] == "REUSE" for r in reuse["recommendations"]
                   if "payment" in r["capability"] or "email" in r["capability"])


def test_duplicate_detection_consolidation(db_session):
    reqs = extract_requirements("The memory system must store memories and retrieve memories.")
    reuse = analyze_reuse(db_session, "memory store memory retrieve memory reason", reqs)
    assert reuse["duplicates"], "overlapping memory capabilities should be flagged"
    assert reuse["duplicates"][0]["recommendation"] == "CONSOLIDATE"
