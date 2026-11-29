# Dreamweaver — Autonomous Architecture Intelligence Engine

**PROJECT_ID:** DREAMWEAVER-001 · **Version:** 1.0.0 · **Language:** Python 3.12+ ·
**Backend:** FastAPI · **Database:** SQLite (local-first) · **ALIR spec:** 1.0

Dreamweaver transforms natural-language objectives into detailed,
technically grounded software architectures and implementation
specifications. It is an architecture authority for **design
recommendations, NOT a governance authority.**

Division of responsibility:

| Project | Role |
|---|---|
| Dreamweaver | Designs |
| Ralph5Ultra | Builds |
| SAIL | Authorizes |
| Synapse Ledger | Records evidence |
| PlayOS | Tests in isolation |
| Aegis | Verifies security |

## Principles

- **LLMs propose. Deterministic engines decide. Governance authorizes.
  Execution follows approved instructions.**
- **Offline-first.** No internet, no API keys, no remote model, no
  Private Cloud Compute, no telemetry. The internet is an optional
  capability, never a dependency.
- **Reuse before rebuild.** A requested capability that already exists
  in the local registry is recommended for reuse or extension, never
  re-implemented. Dreamweaver never invents integrations or capabilities.
- **Inference is never fact.** ALIR-assisted interpretation is labelled
  `INFERRED`; extracted requirements are validated deterministically
  and labelled `DETERMINISTIC`.

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/ -q        # 92 tests
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8006
curl http://127.0.0.1:8006/health
```

## API (summary)

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health, version, ALIR version, integration status |
| GET | `/api/v1/version` | Versions + ALIR provider availability |
| GET | `/api/v1/alir/status` | ALIR availability monitor |
| POST | `/api/v1/designs` | Submit an objective; returns a full design |
| GET | `/api/v1/designs` | List designs |
| GET | `/api/v1/designs/{id}` | Get one design |
| POST | `/api/v1/designs/{id}/validate` | Scored validation report |
| POST | `/api/v1/designs/{id}/handoff` | Versioned implementation package (PROPOSAL only) |
| GET | `/api/v1/registry/projects` | Local registry: 10 ecosystem projects |
| GET | `/api/v1/registry/capabilities` | Local registry capabilities (optional `?q=`) |
| GET | `/api/v1/integrations/status` | SAIL / Synapse / Ralph adapter status (UNINTEGRATED) |

Full specification: `API_SPECIFICATION.md`.

## Architecture

See `ARCHITECTURE.md` (system design), `DESIGN_ENGINE.md` (how designs
are produced), `SECURITY.md` (threat model and boundaries),
`TEST_REPORT.md` (real test results), `BUILD_REPORT.md` (build record),
`KNOWN_LIMITATIONS.md` (honest gaps).

## Integration status

All cross-project adapters (SAIL, Synapse, Ralph5Ultra) are explicit
**UNINTEGRATED** stubs that fail closed (CONTRACTS.md §8). Handoff
packages are proposals only: building requires a SAIL decision, a valid
capability lease, and recorded human approval — none of which
Dreamweaver can grant.

## Offline

Dreamweaver passes the 12 non-negotiable offline requirements
(`OFFLINE_FIRST_PROGRAM.md`) plus ALIR_SPEC §6 (13–15). The only live
ALIR provider on this Linux VM is `DeterministicProvider`; the Apple
providers (Foundation Models, Core ML, Vision, Speech) are stubs
returning `available() == false`. On-device validation is outstanding
until run on Apple hardware (iPhone 16 / Mac) and is never claimed here.
