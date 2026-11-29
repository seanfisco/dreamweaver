"""Requirement extraction tests."""

import pytest

from dreamweaver.intelligence.requirement_analyzer import extract_requirements


def test_extracts_functional_requirements():
    reqs = extract_requirements(
        "Build a system that tracks fields and schedules irrigation.")
    verbs = {r["verb"] for r in reqs["functional"]}
    assert "track" in verbs
    assert "schedule" in verbs
    assert all(r["provenance"] == "DETERMINISTIC" for r in reqs["functional"])


def test_extracts_security_requirements():
    reqs = extract_requirements("The system must encrypt audit records and support role-based access.")
    categories = {s["category"] for s in reqs["security"]}
    assert "encryption" in categories
    assert "authorization" in categories


def test_extracts_governance_requirements():
    reqs = extract_requirements("Human approval is required before any action.")
    categories = {g["category"] for g in reqs["governance"]}
    assert "human-approval" in categories
    # Ecosystem defaults are always present.
    assert "sail-authorization" in categories
    assert "evidence-recording" in categories


def test_governance_defaults_present_without_keywords():
    reqs = extract_requirements("Build a simple calculator.")
    categories = {g["category"] for g in reqs["governance"]}
    assert "sail-authorization" in categories
    assert "evidence-recording" in categories


def test_extracts_nonfunctional_offline_requirement():
    reqs = extract_requirements("The system must work offline with no internet connection.")
    categories = {n["category"] for n in reqs["nonfunctional"]}
    assert "offline-first" in categories


def test_extracts_entities():
    reqs = extract_requirements("Track farms, fields, crops and soil sensors.")
    assert "farm" in reqs["entities"]
    assert "field" in reqs["entities"]
    assert "crop" in reqs["entities"]


def test_acceptance_criteria_reference_requirements():
    reqs = extract_requirements("Track fields and monitor sensors.")
    req_ids = {r["id"] for r in reqs["functional"]}
    for ac in reqs["acceptance_criteria"]:
        assert ac["requirement_id"] in req_ids
        assert ac["provenance"] == "DETERMINISTIC"


def test_empty_objective_rejected():
    with pytest.raises(ValueError):
        extract_requirements("")
    with pytest.raises(ValueError):
        extract_requirements("   ")


def test_alir_hints_are_labelled_inferred():
    hints = [{"category": "security", "hint": "mentions security", "provenance": "INFERRED"}]
    reqs = extract_requirements("Track fields.", alir_hints=hints)
    assert reqs["inferred_hints"]
    assert all(h["provenance"] == "INFERRED" for h in reqs["inferred_hints"])
    # Inferred hints never become deterministic requirements.
    assert all(r["provenance"] == "DETERMINISTIC"
               for r in reqs["functional"] + reqs["security"] + reqs["governance"])


def test_deterministic_same_input_same_output():
    a = extract_requirements("Track fields, encrypt records, require human approval.")
    b = extract_requirements("Track fields, encrypt records, require human approval.")
    assert a == b
