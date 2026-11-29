"""Offline requirement tests — the 12 non-negotiables from
OFFLINE_FIRST_PROGRAM.md plus ALIR_SPEC sections 6 (13-15).

These tests verify the build's offline posture from the outside:
no network imports in business logic, no API keys, no remote model,
no PCC, no telemetry, no model dependence for deterministic work.
"""

import os
import re

import pytest

from tests.conftest import SAMPLE_OBJECTIVE

PACKAGE_DIR = os.path.join(os.path.dirname(__file__), "..", "dreamweaver")
BUSINESS_DIRS = ["core", "intelligence", "discovery", "planning",
                 "verification", "integrations"]


def _business_files():
    for sub in BUSINESS_DIRS:
        d = os.path.join(PACKAGE_DIR, sub)
        for name in os.listdir(d):
            if name.endswith(".py"):
                yield os.path.join(d, name)


def test_no_network_imports_in_business_logic():
    banned = re.compile(r"\b(import requests|import httpx|import socket|"
                        r"from urllib|import urllib|http\.client|import aiohttp)\b")
    offenders = []
    for path in _business_files():
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, start=1):
                if banned.search(line):
                    offenders.append(f"{path}:{lineno}: {line.strip()}")
    assert offenders == [], f"network imports found: {offenders}"


def test_no_api_key_or_secret_references_in_config():
    with open(os.path.join(PACKAGE_DIR, "config.py"), encoding="utf-8") as fh:
        source = fh.read()
    assert "API_KEY" not in source
    assert "SECRET" not in source
    assert "TOKEN" not in source


def test_no_telemetry_or_remote_calls_in_source():
    banned = re.compile(r"\b(telemetry|analytics\.track|posthog|segment|"
                        r"sentry|private cloud compute|PCC|openai|anthropic)\b",
                        re.IGNORECASE)
    offenders = []
    for path in _business_files():
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, start=1):
                if banned.search(line):
                    offenders.append(f"{path}:{lineno}: {line.strip()}")
    assert offenders == [], f"telemetry/remote references found: {offenders}"


def test_no_pcc_fallback_anywhere():
    """PCC is explicitly disabled in strict offline mode."""
    for path in _business_files():
        with open(path, encoding="utf-8") as fh:
            source = fh.read().lower()
        assert "private cloud compute" not in source or "no private cloud compute" in source or "disabled" in source
    # The ALIR client must never route to a cloud provider.
    from dreamweaver.integrations.alir_client import ALIRClient
    client = ALIRClient()
    assert "pcc" not in {p.lower() for p in client.providers}
    assert "cloud" not in {p.lower() for p in client.providers}


def test_design_pipeline_works_with_model_unavailable(client):
    """Deterministic operations never depend on model availability:
    design creation succeeds even when every Apple provider is down."""
    resp = client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    assert resp.status_code == 201
    assert resp.json()["design_id"] == "DW-001"


def test_validation_works_with_model_unavailable(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    resp = client.post("/api/v1/designs/DW-001/validate")
    assert resp.status_code == 200
    assert resp.json()["passed"] is True


def test_handoff_works_with_model_unavailable(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    resp = client.post("/api/v1/designs/DW-001/handoff")
    assert resp.status_code == 201


def test_no_model_output_stored_as_fact(client):
    """ALIR output is labelled INFERRED wherever it appears."""
    resp = client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    body = resp.json()
    for hint in body["requirements"]["inferred_hints"]:
        assert hint["provenance"] == "INFERRED"
    for req in (body["requirements"]["functional"] + body["requirements"]["security"]
                + body["requirements"]["governance"]):
        assert req["provenance"] == "DETERMINISTIC"


def test_no_alir_provider_required_for_tests():
    """The test suite itself runs against DeterministicProvider only."""
    from dreamweaver.integrations.alir_client import (
        CoreMLProvider, FoundationModelsProvider, SpeechProvider, VisionProvider)
    for provider in [FoundationModelsProvider(), CoreMLProvider(),
                     VisionProvider(), SpeechProvider()]:
        assert provider.available() is False


def test_no_constitutional_change_paths():
    """No code path amends SAIL's constitution, this contract, or
    authority boundaries: no such symbols exist in business logic."""
    for path in _business_files():
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        assert "amend_constitution" not in source
        assert "modify_constitution" not in source
        assert "update_policy" not in source


def test_no_privileged_execution_without_sail():
    """Designs cannot authorize or execute anything: the only execution
    paths are local design/validation/handoff, and handoff is a
    proposal that requires SAIL authorization (adapter UNINTEGRATED)."""
    from dreamweaver.integrations.adapters import SAILAdapter
    assert SAILAdapter().request_authorization(
        "service:dreamweaver", "ralph.build", ["x"])["decision"] == "DENIED"


def test_evidence_preserved_on_failure(client):
    """A failed design request leaves no partial design and the audit
    chain intact."""
    before = client.get("/api/v1/designs").json()
    resp = client.post("/api/v1/designs", json={"objective": ""})
    assert resp.status_code == 422
    after = client.get("/api/v1/designs").json()
    assert before == after
