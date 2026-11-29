"""UNINTEGRATED adapter tests — every adapter fails closed."""

from dreamweaver.integrations.adapters import (
    RalphAdapter,
    SAILAdapter,
    SynapseAdapter,
)


def test_sail_adapter_status_unintegrated():
    status = SAILAdapter().status()
    assert status["integration_status"] == "UNINTEGRATED"
    assert status["verification_status"] == "UNKNOWN"


def test_sail_adapter_denies_authorization():
    result = SAILAdapter().request_authorization(
        "agent:muse", "ralph.build", ["project:x"], correlation_id="corr-1")
    assert result["decision"] == "DENIED"
    assert result["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert result["error"]["correlation_id"] == "corr-1"


def test_sail_adapter_lease_check_fails_closed():
    result = SAILAdapter().check_lease("lease-1")
    assert result["lease_valid"] is False


def test_synapse_adapter_does_not_record():
    result = SynapseAdapter().record_event("DESIGN_CREATED", {"x": 1})
    assert result["recorded"] is False
    assert result["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_synapse_adapter_evidence_unknown():
    result = SynapseAdapter().verify_evidence("synapse:abc")
    assert result["verification_status"] == "UNKNOWN"
    assert result["verified"] is False


def test_ralph_adapter_does_not_submit():
    result = RalphAdapter().submit_handoff({"design_id": "DW-001"})
    assert result["submitted"] is False
    assert "proposal only" in result["reason"]


def test_adapters_send_no_requests():
    # Adapters have no HTTP client at all: no attribute that could send.
    for adapter in [SAILAdapter(), SynapseAdapter(), RalphAdapter()]:
        assert not hasattr(adapter, "http_client")
        assert not hasattr(adapter, "session")
        assert not hasattr(adapter, "_post")
