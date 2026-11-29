"""API tests — full endpoint coverage via TestClient (local loopback)."""

from tests.conftest import MEMORY_OBJECTIVE, SAMPLE_OBJECTIVE


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == "dreamweaver"
    assert body["version"] == "1.0.0"
    assert body["alir_version"] == "1.0"
    assert body["offline"] is True
    assert body["integration_status"] == "UNINTEGRATED"


def test_version_reports_alir_providers(client):
    resp = client.get("/api/v1/version")
    assert resp.status_code == 200
    providers = resp.json()["providers"]
    assert providers["foundation-models"]["available"] is False
    assert providers["deterministic"]["available"] is True


def test_alir_status_endpoint(client):
    resp = client.get("/api/v1/alir/status")
    assert resp.status_code == 200
    assert resp.json()["providers"]["core-ml"]["reason"] == "UNAVAILABLE_NO_HARDWARE"


def test_create_design(client):
    resp = client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    assert resp.status_code == 201
    body = resp.json()
    assert body["design_id"] == "DW-001"
    assert body["status"] == "DRAFT"
    assert body["requirements"]["functional"]
    assert body["architecture"]["modules"]
    assert body["architecture"]["dependency_graph"]["valid"] is True
    assert body["reuse_analysis"]["recommendations"]  # farm -> AgriForge reuse


def test_create_design_empty_objective_rejected(client):
    resp = client.post("/api/v1/designs", json={"objective": ""})
    assert resp.status_code == 422


def test_create_design_memory_reuse(client):
    resp = client.post("/api/v1/designs", json={"objective": MEMORY_OBJECTIVE})
    assert resp.status_code == 201
    recs = {r["capability"]: r for r in resp.json()["reuse_analysis"]["recommendations"]}
    assert recs["memory.store"]["project_id"] == "oddkin"


def test_list_designs(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    client.post("/api/v1/designs", json={"objective": MEMORY_OBJECTIVE})
    resp = client.get("/api/v1/designs")
    assert resp.status_code == 200
    assert [d["design_id"] for d in resp.json()] == ["DW-001", "DW-002"]


def test_get_design(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    resp = client.get("/api/v1/designs/DW-001")
    assert resp.status_code == 200
    assert resp.json()["objective"] == SAMPLE_OBJECTIVE


def test_get_missing_design_404(client):
    resp = client.get("/api/v1/designs/DW-999")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_validate_design(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    resp = client.post("/api/v1/designs/DW-001/validate")
    assert resp.status_code == 200
    body = resp.json()
    assert body["passed"] is True
    assert body["scored"]["overall_score"] >= 6.0
    assert body["dependencies"]["valid"] is True
    # State transition recorded.
    assert client.get("/api/v1/designs/DW-001").json()["status"] == "VALIDATED"


def test_validate_missing_design_404(client):
    resp = client.post("/api/v1/designs/DW-999/validate")
    assert resp.status_code == 404


def test_handoff_package_shape(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    client.post("/api/v1/designs/DW-001/validate")
    resp = client.post("/api/v1/designs/DW-001/handoff")
    assert resp.status_code == 201
    package = resp.json()["package"]
    for field in ("design_id", "project_id", "architecture_version", "requirements",
                  "modules", "dependencies", "database_schema", "api_contract",
                  "acceptance_tests", "protected_boundaries", "governance_requirements"):
        assert field in package, f"missing handoff field {field}"
    assert package["architecture_version"] == "1.0.0"
    assert package["status"] == "PROPOSAL"
    assert package["authorization_required"] is True
    assert package["validation_passed"] is True
    # The Ralph adapter is UNINTEGRATED: nothing was submitted.
    assert resp.json()["submission"]["submitted"] is False
    assert client.get("/api/v1/designs/DW-001").json()["status"] == "HANDED_OFF"


def test_handoff_without_validation_is_flagged(client):
    client.post("/api/v1/designs", json={"objective": SAMPLE_OBJECTIVE})
    resp = client.post("/api/v1/designs/DW-001/handoff")
    assert resp.status_code == 201
    assert resp.json()["package"]["validation_passed"] is False
    assert resp.json()["package"]["status"] == "PROPOSAL"


def test_registry_projects(client):
    resp = client.get("/api/v1/registry/projects")
    assert resp.status_code == 200
    ids = {p["project_id"] for p in resp.json()}
    assert ids == {"synapse-ledger", "sail", "aegis", "ralph5ultra", "oddkin",
                   "dreamweaver", "manus-prime", "playos", "agriforge", "ace"}


def test_registry_capabilities_search(client):
    resp = client.get("/api/v1/registry/capabilities", params={"q": "memory"})
    assert resp.status_code == 200
    assert all("memory" in c["capability"] for c in resp.json())
    assert resp.json()


def test_integrations_status_unintegrated(client):
    resp = client.get("/api/v1/integrations/status")
    assert resp.status_code == 200
    for service in ("sail", "synapse", "ralph"):
        assert resp.json()[service]["integration_status"] == "UNINTEGRATED"
        assert resp.json()[service]["verification_status"] == "UNKNOWN"


def test_correlation_id_propagated(client):
    resp = client.get("/health", headers={"X-Correlation-Id": "corr-test-123"})
    assert resp.headers["X-Correlation-Id"] == "corr-test-123"
