# Dreamweaver — API Specification

Version 1.0.0. Base URL (local only): `http://127.0.0.1:8006`.
All responses are JSON. Errors use the INTEGRATION_CONTRACT.md §6
error envelope (`envelope_version`, `kind: "ERROR"`, `error.code`,
`error.message`, `error.retryable`, `error.correlation_id`,
`error.detail`). Clients may send `X-Correlation-Id`; it is echoed
in the response header and used in audit records.

## GET /health

Returns service health.

```json
{
  "status": "ok",
  "service": "dreamweaver",
  "version": "1.0.0",
  "alir_version": "1.0",
  "contract_version": "1.0",
  "integration_status": "UNINTEGRATED",
  "offline": true
}
```

## GET /api/v1/version

Versions plus ALIR provider availability (see `/api/v1/alir/status`).

## GET /api/v1/alir/status

```json
{
  "alir_version": "1.0",
  "providers": {
    "foundation-models": {"available": false, "reason": "UNAVAILABLE_NO_HARDWARE", "capabilities": []},
    "core-ml":           {"available": false, "reason": "UNAVAILABLE_NO_HARDWARE", "capabilities": []},
    "vision":            {"available": false, "reason": "UNAVAILABLE_NO_HARDWARE", "capabilities": []},
    "speech":            {"available": false, "reason": "UNAVAILABLE_NO_HARDWARE", "capabilities": []},
    "deterministic":     {"available": true,  "reason": "AVAILABLE",
                          "capabilities": ["classify", "summarize", "plan-assist", "extract-requirements"]}
  }
}
```

## POST /api/v1/designs — 201

Request:

```json
{
  "objective": "Build a farm management system that tracks fields and crops ...",
  "project_id": "NEW-PROJECT",
  "requested_by": "human:sean"
}
```

`objective` is required (1–10000 chars); empty objectives return
422 `VALIDATION_FAILED`. Response is the full design: `design_id`
(`DW-001`, sequential), `project_id`, `objective`, `requested_by`,
`status: "DRAFT"`, `requirements` (functional / nonfunctional /
security / governance / entities / inferred_hints /
acceptance_criteria), `architecture` (stack, modules, module
hierarchy, dependency graph, database schema, API contract, data
flow, security boundaries, deployment topology, implementation plan),
`reuse_analysis` (matches, recommendations, duplicates), and
`validation: null`.

## GET /api/v1/designs

List all designs in creation order.

## GET /api/v1/designs/{design_id}

Full design. Unknown id → 404 `NOT_FOUND`.

## POST /api/v1/designs/{design_id}/validate

Runs deterministic validation. Response:

```json
{
  "scored": {
    "criteria": {
      "simplicity": {"score": 8.0, "reason": "..."},
      "scalability": {"score": 8.0, "reason": "..."},
      "security": {"score": 9.0, "reason": "..."},
      "maintainability": {"score": 10.0, "reason": "..."},
      "determinism": {"score": 10.0, "reason": "..."},
      "auditability": {"score": 10.0, "reason": "..."},
      "governance_compatibility": {"score": 10.0, "reason": "..."}
    },
    "overall_score": 9.29,
    "pass_threshold": 6.0,
    "passed": true,
    "method": "deterministic-rule-based"
  },
  "dependencies": {
    "valid": true, "errors": [],
    "topological_order": ["core", "api", "governance", "ledger", "storage"],
    "missing_dependencies": [], "cycle_nodes": [], "conflicts": []
  },
  "passed": true
}
```

Sets the design status to `VALIDATED`. Unknown id → 404.

## POST /api/v1/designs/{design_id}/handoff — 201

Returns the versioned implementation package (see DESIGN_ENGINE.md
§5) plus the Ralph submission outcome:

```json
{
  "package": { "...": "...", "status": "PROPOSAL", "authorization_required": true },
  "submission": {
    "envelope_version": "1.0", "kind": "ERROR",
    "error": {"code": "SERVICE_UNAVAILABLE",
              "message": "Adapter is UNINTEGRATED ... Failing closed.",
              "retryable": false, "correlation_id": "...",
              "detail": {"integration_status": "UNINTEGRATED",
                         "verification_status": "UNKNOWN", "service": "ralph5ultra"}},
    "submitted": false,
    "reason": "Ralph adapter UNINTEGRATED; handoff is a proposal only."
  },
  "note": "Handoff package is a PROPOSAL. It was not submitted to Ralph5Ultra ..."
}
```

Sets the design status to `HANDED_OFF`. A handoff without prior
validation is allowed but flagged (`validation_passed: false`).
Unknown id → 404.

## GET /api/v1/registry/projects

The 10 seeded ecosystem projects with responsibilities, versions,
status, and capabilities.

## GET /api/v1/registry/capabilities[?q=...]

All registered capabilities (`capability`, `description`,
`provider_id`, `provider_name`). Optional `q` filters by capability
name or description substring.

## GET /api/v1/integrations/status

SAIL / Synapse / Ralph adapter status — all `UNINTEGRATED` /
`UNKNOWN` in Genesis 1.0.0.
