# Dreamweaver — Design Engine

How a natural-language objective becomes a validated architecture and
a versioned implementation package. Version 1.0.0.

## 1. Requirement engine

`intelligence/requirement_analyzer.py` — deterministic rule-based
extraction. No model output is a requirement input.

| Category | How it is detected |
|---|---|
| Functional | Verb lexicon (track, manage, store, search, notify, …) matched as whole words |
| Nonfunctional | Pattern groups: offline-first, scalability, performance, availability, determinism, auditability |
| Security | Pattern groups: encryption, authentication, authorization, audit-logging, secret-handling |
| Governance | Pattern groups: human-approval, SAIL authorization, capability lease, policy compliance, evidence recording |
| Entities | Domain noun lexicon (farm, field, crop, sensor, agent, capability, …) |
| Acceptance criteria | One criterion per functional requirement, derived deterministically |

Ecosystem defaults: every design carries the governance requirements
`SAIL authorization` and `Synapse evidence recording`, because those
are architectural facts of the ecosystem, not inferences.

ALIR hints: the DeterministicProvider may return interpretation hints
(`extract-requirements` task). They are merged as `inferred_hints`
only, labelled `INFERRED`, and never promoted to requirements.

## 2. Ecosystem awareness

`intelligence/consolidation_engine.py` + `discovery/capability_mapper.py`
+ `integrations/registry.py`.

- The registry is seeded with the 10 known ecosystem projects and
  their documented capabilities (Synapse Ledger, SAIL, Aegis,
  Ralph5Ultra, Oddkin, Dreamweaver, Manus Prime, PlayOS, AgriForge, ACE).
- Keyword matching maps objective terms to registered capabilities
  (e.g. "memory" → `memory.store` from Oddkin, "ledger" →
  `ledger.append` from Synapse Ledger).
- Relevance ≥ 2 keyword hits → **REUSE**; 1 hit → **EXTEND**.
- Overlapping capabilities in one domain (e.g. several memory
  capabilities) → **CONSOLIDATE** recommendation.
- Needs with no registered capability → **GAP** report, never an
  invented capability.
- Reused capabilities become `adapter_<project>` modules in the
  architecture, not re-implementations.

## 3. Architecture engine

`intelligence/architecture_reasoner.py` decides, deterministically:

- **Modules:** core, storage, api, governance, ledger (always);
  security (when security requirements exist); intelligence (when
  entities or ALIR hints exist); one adapter per reused capability.
- **Stack:** Python 3.12+, FastAPI, SQLite local-first / PostgreSQL
  hosted. Offline: no remote services at runtime.
- **Schema:** `audit_log` (hash-chained) + one table per detected entity.
- **API contract:** health/version endpoints + CRUD-style endpoints
  per entity + governance/ledger endpoints when those modules exist.
- **Data flow:** input → interpret (ALIR, INFERRED) → decide
  (deterministic core) → authorize (SAIL) → persist → record (Synapse).
- **Security boundaries:** governance, evidence, network, secrets —
  all protected.
- **Deployment topology:** single local host, zero external
  dependencies, no runtime network.

`planning/module_planner.py` validates the module plan (unique names,
dependencies exist). `planning/implementation_planner.py` orders build
steps by topological order and attaches acceptance tests.

## 4. Design validation

`verification/architecture_validator.py` scores seven criteria 0–10,
each with a transparent rule and reason:

| Criterion | Rule (summary) |
|---|---|
| simplicity | module count (≤5 → 10, ≤8 → 8, ≤12 → 5, else 3) |
| scalability | 8 when no external dependencies, else 5 |
| security | 9 when ≥4 protected boundaries, else 5 |
| maintainability | fraction of modules with a responsibility statement × 10 |
| determinism | 10 when no external deps and no runtime network |
| auditability | 10 when the schema has a hash-chained audit log |
| governance compatibility | 10 when governance + ledger adapters present, else 3 |

Overall = mean of the seven; **pass at ≥ 6.0**.
`verification/dependency_validator.py` additionally checks for cycles,
missing dependencies, and adapters referencing unregistered projects.

No model output is ever a validation input.

## 5. Ralph5Ultra handoff

`core/architecture_engine.py::build_handoff_package` produces:

```json
{
  "design_id": "DW-001",
  "project_id": "NEW-PROJECT",
  "architecture_version": "1.0.0",
  "requirements": [],
  "modules": [],
  "dependencies": [],
  "database_schema": {},
  "api_contract": {},
  "acceptance_tests": [],
  "protected_boundaries": [],
  "governance_requirements": [],
  "reuse_analysis": {},
  "validation": {},
  "validation_passed": true,
  "status": "PROPOSAL",
  "authorization_required": true
}
```

The package is a **proposal only**. The Ralph adapter is UNINTEGRATED,
so nothing is submitted. Building requires a SAIL decision, a valid
capability lease, and recorded human approval — this package grants
none of them.

## 6. Discovery tools

- `discovery/repository_analyzer.py` — bounded, read-only directory
  walk (max 500 files, depth 6); counts Python files; reads
  `requirements.txt` when present. Never executes code.
- `discovery/component_detector.py` — AST-based class/function/route
  inventory. Never imports or executes the target code.
