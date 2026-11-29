# Dreamweaver — Known Limitations

Version 1.0.0 (Genesis), 2026-11-29. Honest gaps; none hidden.

## 1. Apple providers are stubs — no on-device validation

`FoundationModelsProvider`, `CoreMLProvider`, `VisionProvider`, and
`SpeechProvider` return `available() == false` on this Linux VM.
The only live provider is `DeterministicProvider`. On-device
validation on Apple hardware (iPhone 16 / Mac) is **outstanding**
and is never claimed from this VM. When the real providers land,
Dreamweaver's design pipeline is unchanged — ALIR is never on the
critical path — but interpretation quality will improve.

## 2. Requirement extraction is keyword-based, not a frontier model

Extraction is deterministic pattern matching over a fixed verb/noun
lexicon. Unusual phrasings, synonyms outside the lexicon, and
multi-sentence requirements spanning sentences may be missed or
under-specified. ALIR hints are labelled INFERRED and never presented
as fact. This is a deliberate trade-off for determinism and offline
operation, not an oversight.

## 3. Registry is seeded, not live-discovered

The local registry contains the 10 known ecosystem projects as of
2026-11-29. It is not synchronized with any live source: new projects,
capability changes, or version bumps must be seeded deliberately.
Anything not in the registry is UNKNOWN, never assumed — which is
correct behaviour, but means reuse recommendations are only as good
as the seed.

## 4. Adapters are UNINTEGRATED

SAIL, Synapse Ledger, and Ralph5Ultra adapters are explicit stubs
failing closed. Consequences:

- No authorization can be obtained: every authorization request is
  DENIED, so no privileged operation can proceed through Dreamweaver.
- No design evidence is recorded in Synapse; the local audit log is
  the only copy.
- Handoff packages are proposals only and are never submitted to
  Ralph5Ultra.

Integration requires an approved Phase 2 contract and passing
integration tests (INTEGRATION_CONTRACT.md §9–10).

## 5. No authentication middleware in Genesis

The API binds to 127.0.0.1 only and has no auth middleware; the
per-service `X-Api-Key` scheme is documented in the API contract but
not enforced. Do not expose port 8006 beyond localhost.

## 6. Local audit log is not the shared record

Until the Synapse adapter is integrated, design evidence exists only
in Dreamweaver's local SQLite audit log. If the local store is lost,
the evidence is lost — the "no loss of evidence" offline requirement
is satisfied for operation failures (failed requests create no
partial state), not for loss of the local disk.

## 7. Single-node SQLite, no concurrency hardening

The store is a single SQLite file with `check_same_thread=False`.
Concurrent writes from multiple processes are not a supported
deployment shape in Genesis.

## 8. Docker compose file is not run

`docker-compose.yml` is written for documentation of the intended
local deployment. Docker is unavailable on this host; the file has
not been executed or validated against a real Docker daemon.
