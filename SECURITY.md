# Dreamweaver — Security

Version 1.0.0 (Genesis). Threat model and boundaries.

## What Dreamweaver is

A local design-intelligence service. It reads objectives, consults a
local registry, and produces design documents. It holds no secrets,
makes no outbound network calls, and performs no privileged action.

## Protected boundaries

| Boundary | Rule |
|---|---|
| Governance | Only SAIL authorizes. Dreamweaver never authorizes itself or anything else. The SAIL adapter is UNINTEGRATED; every authorization request returns DENIED. |
| Evidence | Only Synapse Ledger is the shared evidence foundation. The local audit log is a local copy, never the shared record. The Synapse adapter is UNINTEGRATED. |
| Execution | Dreamweaver executes nothing on behalf of a design. Handoff packages are proposals; the Ralph adapter is UNINTEGRATED and submits nothing. |
| Network | No outbound network access at runtime. Business-logic modules contain no network imports (enforced by test `test_no_network_imports_in_business_logic`). |
| Secrets | No API keys, tokens, or credentials exist in this project. Config contains no secret references (enforced by test). Secrets never appear in payloads, logs, or audit records. |
| Constitution | No code path amends SAIL's constitution, the integration contract, or authority boundaries (enforced by test). |

## Audit

- Local audit log is append-only and hash-chained (SHA-256 over
  canonical JSON, genesis previous_hash = 64 zeroes), per CONTRACTS.md
  §5. `audit.verify_audit_chain()` recomputes every hash and link;
  tampering is detected (tested).
- Inference audit records contain hashes of model input/output only —
  never raw input, never secrets (ALIR_SPEC §5).
- Audit records are never deleted or rewritten; corrections are new
  records.

## Input handling

- Objectives are validated (non-empty, ≤ 10000 chars). Empty
  objectives return 422 and create no partial state.
- The repository analyzer and component detector are read-only and
  bounded (max 500 files / depth 6 / 200 files); they never execute
  target code (AST parsing only).
- ALIR structured output is validated against its schema before use;
  invalid output is discarded, never repaired.

## Known risks (see also KNOWN_LIMITATIONS.md)

- **Local API key is a dev placeholder.** Per-service `X-Api-Key`
  authentication is documented in the API contract but not enforced
  by an auth middleware in Genesis; the service binds to 127.0.0.1
  only. Do not expose the port beyond localhost.
- **Local audit log is not the shared record.** Until the Synapse
  adapter is integrated, design evidence exists only locally. This is
  recorded, not hidden.
- **Requirement extraction is keyword-based.** It is deterministic
  and honest about its limits, but it is not a frontier language
  model: unusual phrasings may be missed. ALIR hints are labelled
  INFERRED and never presented as fact.
