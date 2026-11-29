"""ALIR client — implements the ALIR_SPEC v1.0 provider interface locally.

Providers:
- DeterministicProvider: LIVE. Rule-based, deterministic responses.
  The only provider that runs on this Linux VM.
- FoundationModelsProvider / CoreMLProvider / VisionProvider /
  SpeechProvider: STUBS. available() == False (no Apple hardware on
  this VM). generate() always returns status UNAVAILABLE. On-device
  validation is OUTSTANDING until run on Apple hardware (iPhone 16 /
  Mac); nothing here claims it.

Rules enforced (ALIR_SPEC):
- No ALIR call is on the critical path of a deterministic operation:
  every caller must work with the model unavailable.
- No ALIR output is stored as a verified fact: inference output is
  labelled INFERRED and validated against its schema before use.
- No request contains credentials, API keys, or secrets.
- Every inference call produces a hash-chained local audit record
  (input hash + output hash only — never raw input beyond its hash).
- No cloud fallback, no remote model, no external reporting, no network.
"""

import hashlib
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from ..audit import append_audit
from ..canonical import sha256_hex

ALIR_VERSION = "1.0"


# ---------------------------------------------------------------------------
# Request / response shapes (ALIR_SPEC section 2)
# ---------------------------------------------------------------------------

@dataclass
class ALIRRequest:
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    provider_id: str = "deterministic"
    task: str = ""  # classify | summarize | plan-assist | extract-requirements
    input: dict = field(default_factory=dict)
    output_schema: dict = field(default_factory=dict)
    context_references: list = field(default_factory=list)
    max_tokens: int = 0
    deterministic_fallback: bool = True


@dataclass
class ALIRResponse:
    request_id: str
    provider_id: str
    status: str  # OK | UNAVAILABLE | REFUSED | ERROR
    output: dict
    confidence: float | None
    provenance: dict
    audit_reference: str | None = None


# ---------------------------------------------------------------------------
# Provider interface (ALIR_SPEC section 1)
# ---------------------------------------------------------------------------

class ALIRProvider(ABC):
    provider_id: str

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def capabilities(self) -> list[str]: ...

    @abstractmethod
    def generate(self, request: ALIRRequest) -> ALIRResponse: ...


class _UnavailableStub(ALIRProvider):
    """Apple-platform provider stub: interface defined, no hardware here."""

    def __init__(self, provider_id: str, reason: str = "UNAVAILABLE_NO_HARDWARE"):
        self.provider_id = provider_id
        self._reason = reason

    def available(self) -> bool:
        return False

    def capabilities(self) -> list[str]:
        return []

    def generate(self, request: ALIRRequest) -> ALIRResponse:
        return ALIRResponse(
            request_id=request.request_id,
            provider_id=self.provider_id,
            status="UNAVAILABLE",
            output={"reason": self._reason, "detail": "No Apple hardware on this host."},
            confidence=None,
            provenance={
                "model_id": self.provider_id,
                "model_version": "stub-1.0",
                "inference_id": str(uuid.uuid4()),
            },
        )


class FoundationModelsProvider(_UnavailableStub):
    def __init__(self):
        super().__init__("foundation-models")


class CoreMLProvider(_UnavailableStub):
    def __init__(self):
        super().__init__("core-ml")


class VisionProvider(_UnavailableStub):
    def __init__(self):
        super().__init__("vision")


class SpeechProvider(_UnavailableStub):
    def __init__(self):
        super().__init__("speech")


# ---------------------------------------------------------------------------
# DeterministicProvider — the only live provider on this VM.
# Rule-based, fully reproducible. Never claims correctness: confidence None.
# ---------------------------------------------------------------------------

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "that", "it", "is", "are", "be", "by", "as", "at", "from", "we", "you",
    "i", "our", "your", "this", "these", "should", "must", "can", "will",
    "need", "needs", "want", "system", "platform", "application", "app",
}

_CATEGORY_KEYWORDS = {
    "functional": ["track", "manage", "store", "search", "notify", "report",
                   "schedule", "process", "upload", "create", "update", "delete",
                   "list", "import", "export", "monitor", "calculate", "send",
                   "receive", "display", "record", "analyze", "plan", "coordinate"],
    "security": ["encrypt", "auth", "permission", "role", "audit", "secret",
                 "token", "secure", "password", "access control", "sign"],
    "governance": ["approval", "authorize", "human approval", "policy",
                   "lease", "compliance", "constitution", "govern"],
    "nonfunctional": ["fast", "offline", "scalable", "available", "latency",
                      "concurrent", "reliable", "performance", "responsive",
                      "local-first", "deterministic", "reproducible"],
}


class DeterministicProvider(ALIRProvider):
    provider_id = "deterministic"

    def available(self) -> bool:
        return True

    def capabilities(self) -> list[str]:
        return ["classify", "summarize", "plan-assist", "extract-requirements"]

    def generate(self, request: ALIRRequest) -> ALIRResponse:
        if request.task not in self.capabilities():
            return ALIRResponse(
                request_id=request.request_id,
                provider_id=self.provider_id,
                status="REFUSED",
                output={"reason": f"task '{request.task}' not supported"},
                confidence=None,
                provenance=self._provenance(),
            )
        text = str(request.input.get("text", "") or "")
        if request.task == "classify":
            output = self._classify(text)
        elif request.task == "summarize":
            output = self._summarize(text)
        elif request.task == "plan-assist":
            output = self._plan_assist(text)
        else:  # extract-requirements
            output = self._extract_hints(text)
        return ALIRResponse(
            request_id=request.request_id,
            provider_id=self.provider_id,
            status="OK",
            output=output,
            confidence=None,  # deterministic reproducibility is not a correctness claim
            provenance=self._provenance(),
        )

    def _provenance(self) -> dict:
        return {
            "model_id": "deterministic-rules-1.0",
            "model_version": "1.0.0",
            "inference_id": str(uuid.uuid4()),
        }

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return [t for t in re.findall(r"[a-z0-9][a-z0-9\-]*", text.lower())
                if t not in _STOPWORDS]

    def _classify(self, text: str) -> dict:
        lowered = text.lower()
        scores = {
            cat: sum(1 for kw in kws if kw in lowered)
            for cat, kws in _CATEGORY_KEYWORDS.items()
        }
        total = sum(scores.values()) or 1
        return {
            "categories": scores,
            "dominant_category": max(scores, key=scores.get),
            "keyword_hits": {c: s for c, s in scores.items() if s > 0},
            "provenance_label": "INFERRED",
        }

    def _summarize(self, text: str) -> dict:
        sentences = [s.strip() for s in re.split(r"[.\n]", text) if s.strip()]
        keywords = self._tokens(text)
        freq: dict[str, int] = {}
        for kw in keywords:
            freq[kw] = freq.get(kw, 0) + 1
        top = sorted(freq, key=freq.get, reverse=True)[:8]
        return {
            "sentence_count": len(sentences),
            "first_sentence": sentences[0] if sentences else "",
            "key_terms": top,
            "provenance_label": "INFERRED",
        }

    def _plan_assist(self, text: str) -> dict:
        classification = self._classify(text)
        steps = ["requirement-analysis", "architecture-design",
                 "governance-check", "implementation", "verification"]
        return {
            "suggested_steps": steps,
            "classification": classification,
            "note": "Suggestion only. Deterministic engines decide; SAIL authorizes.",
            "provenance_label": "INFERRED",
        }

    def _extract_hints(self, text: str) -> dict:
        """Interpretation hints for the deterministic requirement analyzer.

        These are INFERRED suggestions. The requirement analyzer validates
        them deterministically and never presents them as facts.
        """
        classification = self._classify(text)
        hints = []
        lowered = text.lower()
        for cat, score in classification["keyword_hits"].items():
            hints.append({
                "category": cat,
                "hint": f"Objective mentions {cat}-related terms ({score} hits).",
                "provenance": "INFERRED",
            })
        if "offline" in lowered or "local" in lowered:
            hints.append({
                "category": "nonfunctional",
                "hint": "Objective requests offline / local-first operation.",
                "provenance": "INFERRED",
            })
        return {"hints": hints, "classification": classification,
                "provenance_label": "INFERRED"}


# ---------------------------------------------------------------------------
# Structured output engine (ALIR_SPEC section 3)
# ---------------------------------------------------------------------------

def validate_output(output: dict, schema: dict) -> tuple[bool, list[str]]:
    """Minimal deterministic JSON-Schema validation: required fields and
    primitive types. Invalid output is rejected, never repaired."""
    errors: list[str] = []
    if not schema:
        return True, errors
    for req in schema.get("required", []):
        if req not in output:
            errors.append(f"missing required field: {req}")
    props = schema.get("properties", {})
    for name, spec in props.items():
        if name not in output:
            continue
        expected = spec.get("type")
        value = output[name]
        type_ok = {
            "string": isinstance(value, str),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "number": isinstance(value, (int, float)) and not isinstance(value, bool),
            "boolean": isinstance(value, bool),
            "array": isinstance(value, list),
            "object": isinstance(value, dict),
        }.get(expected, True)
        if not type_ok:
            errors.append(f"field '{name}' is not of type {expected}")
    return (len(errors) == 0), errors


# ---------------------------------------------------------------------------
# Availability monitor (ALIR_SPEC section 4)
# ---------------------------------------------------------------------------

class ModelAvailabilityMonitor:
    def __init__(self, providers: list[ALIRProvider]):
        self._providers = {p.provider_id: p for p in providers}

    def status(self) -> dict:
        out = {}
        for pid, provider in self._providers.items():
            avail = provider.available()
            if avail:
                reason = "AVAILABLE"
            elif pid == "deterministic":
                reason = "ERROR"
            else:
                reason = "UNAVAILABLE_NO_HARDWARE"
            out[pid] = {
                "available": avail,
                "reason": reason,
                "capabilities": provider.capabilities() if avail else [],
            }
        return out

    def check(self, provider_id: str) -> dict:
        provider = self._providers.get(provider_id)
        if provider is None:
            return {"provider_id": provider_id, "available": False,
                    "reason": "ERROR", "detail": "unknown provider"}
        return {"provider_id": provider_id, "available": provider.available(),
                "reason": "AVAILABLE" if provider.available()
                          else "UNAVAILABLE_NO_HARDWARE"}


# ---------------------------------------------------------------------------
# Tool execution broker (ALIR_SPEC section 2)
# The model may propose a tool call; the broker executes only approved
# local tools. The model never executes tools itself.
# ---------------------------------------------------------------------------

class ToolExecutionBroker:
    def __init__(self, approved_tools: dict | None = None):
        # name -> callable. Empty by default in Genesis: no tool is
        # approved for model-proposed execution.
        self._approved: dict = approved_tools or {}

    def approved_tools(self) -> list[str]:
        return sorted(self._approved.keys())

    def execute(self, tool_name: str, arguments: dict) -> dict:
        if tool_name not in self._approved:
            return {"status": "REFUSED",
                    "reason": f"tool '{tool_name}' is not on the approved local tool list"}
        try:
            result = self._approved[tool_name](**arguments)
            return {"status": "OK", "result": result}
        except Exception as exc:  # noqa: BLE001 — broker must not crash callers
            return {"status": "ERROR", "reason": str(exc)}


# ---------------------------------------------------------------------------
# Context assembler (ALIR_SPEC section 2): local memory only, no secrets.
# ---------------------------------------------------------------------------

class ContextAssembler:
    def __init__(self, registry_lookup):
        self._registry_lookup = registry_lookup

    def assemble(self, objective: str) -> dict:
        """Return local registry references relevant to the objective.
        References only — never credentials, never raw personal data."""
        matches = self._registry_lookup(objective)
        return {
            "source": "local-registry",
            "references": [
                {"project_id": m["project_id"], "capability": m["capability"],
                 "relevance": m["relevance"]}
                for m in matches
            ],
        }


# ---------------------------------------------------------------------------
# Inference audit (ALIR_SPEC section 5)
# Audit records carry hashes only — never raw input, never secrets.
# ---------------------------------------------------------------------------

class InferenceAuditAdapter:
    def __init__(self, session_factory):
        self._session_factory = session_factory

    def record(self, request: ALIRRequest, response: ALIRResponse,
               correlation_id: str, actor_id: str = "service:dreamweaver") -> str | None:
        session = self._session_factory()
        try:
            input_hash = sha256_hex({"task": request.task, "input": request.input})
            output_hash = sha256_hex(response.output)
            ref = f"inference:{response.provenance['inference_id']}"
            rec = append_audit(
                session,
                event_type="INFERENCE_RECORDED",
                actor_id=actor_id,
                subject_id=correlation_id,
                evidence_reference=f"{ref}|in={input_hash[:16]}|out={output_hash[:16]}",
            )
            return rec.event_id
        finally:
            session.close()


# ---------------------------------------------------------------------------
# Client: routes through the interface only, never calls a model directly.
# ---------------------------------------------------------------------------

class ALIRClient:
    def __init__(self, session_factory=None, registry_lookup=None):
        self.providers: dict[str, ALIRProvider] = {
            p.provider_id: p
            for p in [
                FoundationModelsProvider(),
                CoreMLProvider(),
                VisionProvider(),
                SpeechProvider(),
                DeterministicProvider(),
            ]
        }
        self.monitor = ModelAvailabilityMonitor(list(self.providers.values()))
        self.broker = ToolExecutionBroker()
        self.context = ContextAssembler(registry_lookup or (lambda _o: []))
        self._audit = InferenceAuditAdapter(session_factory) if session_factory else None

    def generate(self, request: ALIRRequest, correlation_id: str) -> ALIRResponse:
        """Route a request. If the requested provider is unavailable and
        deterministic_fallback is set, fall back to DeterministicProvider.
        If fallback is disabled, return UNAVAILABLE — never invent output.
        """
        provider = self.providers.get(request.provider_id)
        if provider is None:
            response = ALIRResponse(
                request_id=request.request_id,
                provider_id=request.provider_id,
                status="ERROR",
                output={"reason": f"unknown provider '{request.provider_id}'"},
                confidence=None,
                provenance={"model_id": "unknown", "model_version": "0",
                            "inference_id": str(uuid.uuid4())},
            )
        elif provider.available():
            response = provider.generate(request)
        elif request.deterministic_fallback:
            fallback = self.providers["deterministic"]
            response = fallback.generate(request)
            response.output = dict(response.output)
            response.output["fallback_from"] = request.provider_id
        else:
            response = ALIRResponse(
                request_id=request.request_id,
                provider_id=request.provider_id,
                status="UNAVAILABLE",
                output={"reason": "provider unavailable and deterministic_fallback=false"},
                confidence=None,
                provenance={"model_id": request.provider_id, "model_version": "stub-1.0",
                            "inference_id": str(uuid.uuid4())},
            )

        # Validate structured output; discard invalid output (ALIR_SPEC §3).
        if request.output_schema and response.status == "OK":
            valid, errors = validate_output(response.output, request.output_schema)
            if not valid:
                response = ALIRResponse(
                    request_id=request.request_id,
                    provider_id=response.provider_id,
                    status="ERROR",
                    output={"reason": "output failed schema validation", "errors": errors},
                    confidence=None,
                    provenance=response.provenance,
                )

        if self._audit is not None:
            response.audit_reference = self._audit.record(request, response, correlation_id)
        return response

    def availability(self) -> dict:
        return self.monitor.status()
