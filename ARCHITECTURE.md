# Dreamweaver — Architecture

Version 1.0.0 (Genesis), 2026-11-29. Python 3.12+, FastAPI, SQLite.
Offline-first, ALIR spec v1.0, CONTRACTS.md v1.0, INTEGRATION_CONTRACT.md v1.0.

## System overview

```
USER OBJECTIVE (natural language)
        |
        v
  +------------------ API (FastAPI) ------------------+
  | POST /api/v1/designs  GET /api/v1/designs/{id}    |
  | POST .../validate     POST .../handoff            |
  +---------------------------------------------------+
        |
        v
  CORE — architecture_engine.py (design pipeline)
        |
        +--> INTELLIGENCE
        |      requirement_analyzer.py   (deterministic extraction)
        |      architecture_reasoner.py  (module + stack decisions)
        |      dependency_analyzer.py    (graph, topo order, cycles)
        |      consolidation_engine.py   (reuse-before-rebuild)
        |
        +--> DISCOVERY
        |      repository_analyzer.py    (read-only local inspection)
        |      component_detector.py     (AST-based, no execution)
        |      capability_mapper.py      (registry lookup + gaps)
        |
        +--> PLANNING
        |      system_designer.py        (full architecture document)
        |      module_planner.py         (validated module plan)
        |      api_designer.py           (versioned API contract)
        |      implementation_planner.py (ordered build steps)
        |
        +--> VERIFICATION
        |      architecture_validator.py (7-criterion scored report)
        |      dependency_validator.py   (cycles/missing/unregistered)
        |
        +--> INTEGRATIONS
               alir_client.py   (ALIR provider interface, local)
               registry.py      (seeded local knowledge base)
               adapters.py      (SAIL / Synapse / Ralph — UNINTEGRATED)
        |
        v
  SQLite store: designs, handoff_packages, registry, audit_log
```

## Data model (SQLite)

- `designs` — design_id (DW-001…), project_id, objective, requested_by,
  status (DRAFT → VALIDATED → HANDED_OFF), requirements JSON,
  architecture JSON, reuse_analysis JSON, validation JSON, timestamps.
- `handoff_packages` — design_id, package_version, package JSON, status
  (always PROPOSAL in Genesis).
- `registry_projects` — seeded with the 10 ecosystem projects and their
  documented capabilities.
- `audit_records` — append-only, hash-chained local audit log
  (CONTRACTS.md §5). Local copy only; Synapse is the shared record
  when integrated.

## Design pipeline

1. **Objective in.** Rejected if empty (VALIDATION_FAILED, 422).
2. **ALIR assist (optional).** The `foundation-models` provider is
   requested with `deterministic_fallback=true`; on this VM it falls
   back to `DeterministicProvider`. Hints are labelled INFERRED. Any
   ALIR failure is caught: the deterministic pipeline runs unchanged.
3. **Requirement extraction.** Deterministic keyword/pattern rules
   produce functional, nonfunctional, security, and governance
   requirements, entities, and acceptance criteria — all labelled
   DETERMINISTIC. Ecosystem governance defaults (SAIL authorization,
   Synapse evidence recording) are always added.
4. **Reuse analysis.** The objective is matched against the local
   registry. Matches become REUSE (strong) or EXTEND (partial)
   recommendations; overlapping capabilities become CONSOLIDATE
   opportunities. Unmatched needs are reported as GAPs, never invented.
5. **Architecture generation.** The reasoner decides modules (core,
   storage, api, governance, ledger always; security and intelligence
   when indicated; one adapter module per reused capability), stack
   (Python 3.12, FastAPI, SQLite), database schema (audit_log + one
   table per detected entity), API contract, data flow, security
   boundaries, deployment topology (local-first, zero external deps),
   and an ordered implementation plan.
6. **Validation (on demand).** Seven scored criteria
   (simplicity, scalability, security, maintainability, determinism,
   auditability, governance compatibility), each with a transparent
   reason; overall = mean; pass at ≥ 6.0. Dependency validation checks
   cycles, missing dependencies, and adapters to unregistered projects.
7. **Handoff (on demand).** A versioned (1.0.0) implementation package
   for Ralph5Ultra, status PROPOSAL, `authorization_required: true`.
   The Ralph adapter is UNINTEGRATED, so nothing is submitted.

## ALIR integration

`integrations/alir_client.py` implements ALIR_SPEC v1.0 locally:

- Providers: `DeterministicProvider` (LIVE) and Apple stubs
  (`FoundationModelsProvider`, `CoreMLProvider`, `VisionProvider`,
  `SpeechProvider`) with `available() == False`.
- `ALIRClient.generate()` routes through the interface only, falls
  back to the deterministic provider when requested, validates
  structured output against its schema (invalid output discarded),
  and records a hash-chained inference audit record (hashes only).
- `ModelAvailabilityMonitor` reports per-provider availability and
  reason (`UNAVAILABLE_NO_HARDWARE` for Apple providers here).
- `ToolExecutionBroker` executes only approved local tools; the
  approved list is empty in Genesis, so every model-proposed tool
  call is REFUSED.
- `ContextAssembler` assembles context from the local registry only.

## Authority boundaries

- Dreamweaver **designs only**. It cannot authorize (SAIL), record
  shared evidence (Synapse), execute builds (Ralph5Ultra), or deploy.
- No ledger, governance engine, or identity authority is created here.
- All cross-project adapters are UNINTEGRATED stubs failing closed
  with the INTEGRATION_CONTRACT.md §6 error envelope.
- No autonomous constitutional changes: no code path exists that
  amends SAIL's constitution, this contract, or authority boundaries.
