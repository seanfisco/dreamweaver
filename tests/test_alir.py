"""ALIR provider, monitor, broker, and audit tests."""

import uuid

from dreamweaver.integrations.alir_client import (
    ALIRClient,
    ALIRRequest,
    CoreMLProvider,
    DeterministicProvider,
    FoundationModelsProvider,
    ModelAvailabilityMonitor,
    SpeechProvider,
    ToolExecutionBroker,
    VisionProvider,
    validate_output,
)


def test_apple_providers_unavailable():
    for provider in [FoundationModelsProvider(), CoreMLProvider(),
                     VisionProvider(), SpeechProvider()]:
        assert provider.available() is False
        response = provider.generate(ALIRRequest(task="classify", input={"text": "x"}))
        assert response.status == "UNAVAILABLE"
        assert response.confidence is None


def test_deterministic_provider_available():
    provider = DeterministicProvider()
    assert provider.available() is True
    assert "classify" in provider.capabilities()
    assert "extract-requirements" in provider.capabilities()


def test_deterministic_provider_classifies():
    response = DeterministicProvider().generate(
        ALIRRequest(task="classify", input={"text": "encrypt records and require human approval"}))
    assert response.status == "OK"
    assert response.output["dominant_category"] in ("security", "governance")
    assert response.output["provenance_label"] == "INFERRED"
    assert response.confidence is None  # never a claim of correctness


def test_deterministic_provider_refuses_unknown_task():
    response = DeterministicProvider().generate(
        ALIRRequest(task="write-poetry", input={"text": "x"}))
    assert response.status == "REFUSED"


def test_deterministic_provider_is_deterministic():
    provider = DeterministicProvider()
    req = ALIRRequest(task="summarize", input={"text": "Track fields. Monitor soil. Schedule irrigation."})
    a = provider.generate(req)
    b = provider.generate(ALIRRequest(task="summarize", input={"text": "Track fields. Monitor soil. Schedule irrigation."}))
    assert a.output == b.output


def test_client_falls_back_to_deterministic():
    client = ALIRClient()
    response = client.generate(
        ALIRRequest(provider_id="foundation-models", task="classify",
                    input={"text": "encrypt records"}, deterministic_fallback=True),
        correlation_id=str(uuid.uuid4()))
    assert response.status == "OK"
    assert response.output.get("fallback_from") == "foundation-models"


def test_client_no_fallback_returns_unavailable():
    client = ALIRClient()
    response = client.generate(
        ALIRRequest(provider_id="foundation-models", task="classify",
                    input={"text": "encrypt records"}, deterministic_fallback=False),
        correlation_id=str(uuid.uuid4()))
    assert response.status == "UNAVAILABLE"


def test_client_rejects_unknown_provider():
    client = ALIRClient()
    response = client.generate(
        ALIRRequest(provider_id="no-such-provider", task="classify", input={"text": "x"}),
        correlation_id=str(uuid.uuid4()))
    assert response.status == "ERROR"


def test_structured_output_validation():
    schema = {"required": ["categories"],
              "properties": {"categories": {"type": "object"}}}
    valid, errors = validate_output({"categories": {}}, schema)
    assert valid is True
    valid, errors = validate_output({}, schema)
    assert valid is False
    assert any("categories" in e for e in errors)
    valid, errors = validate_output({"categories": "not-a-dict"}, schema)
    assert valid is False


def test_client_discards_invalid_structured_output():
    client = ALIRClient()
    # DeterministicProvider classify output has no "must_have" field.
    response = client.generate(
        ALIRRequest(provider_id="deterministic", task="classify",
                    input={"text": "track fields"},
                    output_schema={"required": ["must_have"]}),
        correlation_id=str(uuid.uuid4()))
    assert response.status == "ERROR"
    assert "schema validation" in response.output["reason"]


def test_availability_monitor():
    monitor = ModelAvailabilityMonitor([FoundationModelsProvider(), DeterministicProvider()])
    status = monitor.status()
    assert status["foundation-models"]["available"] is False
    assert status["foundation-models"]["reason"] == "UNAVAILABLE_NO_HARDWARE"
    assert status["deterministic"]["available"] is True
    assert status["deterministic"]["reason"] == "AVAILABLE"


def test_tool_broker_refuses_unapproved_tools():
    broker = ToolExecutionBroker()
    result = broker.execute("delete_everything", {})
    assert result["status"] == "REFUSED"


def test_tool_broker_executes_approved_tools_only():
    broker = ToolExecutionBroker({"echo": lambda text: text})
    assert broker.execute("echo", {"text": "hi"}) == {"status": "OK", "result": "hi"}
    assert broker.execute("other", {})["status"] == "REFUSED"


def test_inference_audit_records_hashes_only(session_factory):
    client = ALIRClient(session_factory=session_factory)
    response = client.generate(
        ALIRRequest(provider_id="deterministic", task="classify",
                    input={"text": "secret-value-must-not-appear"}),
        correlation_id=str(uuid.uuid4()))
    assert response.status == "OK"
    assert response.audit_reference is not None
    # The audit record must not contain the raw input text.
    session = session_factory()
    from dreamweaver.db import AuditRecord
    records = session.query(AuditRecord).all()
    assert records
    for rec in records:
        assert "secret-value-must-not-appear" not in (rec.evidence_reference or "")
    session.close()
