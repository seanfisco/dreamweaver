"""UNINTEGRATED adapter stubs — fail closed (CONTRACTS.md section 8).

These adapters define the interface Dreamweaver will use when the
Phase 2 integration contracts are approved and integration tests pass.
In Genesis 1.0.0 they are explicit stubs: every action returns the
contract section 6 error envelope, verification status is UNKNOWN,
and no HTTP request is ever made. A caller that needs authorization
or recording must treat the answer as "not available — deny / do not
proceed", never as approval.
"""

from .. import CONTRACT_VERSION

_ERROR = {
    "envelope_version": "1.0",
    "kind": "ERROR",
    "error": {
        "code": "SERVICE_UNAVAILABLE",
        "message": "Adapter is UNINTEGRATED: no integration contract approved "
                   "and no integration tests passed. Failing closed.",
        "retryable": False,
        "correlation_id": None,
        "detail": {"integration_status": "UNINTEGRATED",
                   "verification_status": "UNKNOWN"},
    },
}


class _UnintegratedAdapter:
    service_name: str

    def status(self) -> dict:
        return {
            "service": self.service_name,
            "integration_status": "UNINTEGRATED",
            "verification_status": "UNKNOWN",
            "contract_version": CONTRACT_VERSION,
            "detail": "No integration contract approved for this adapter. "
                      "Failing closed; no request is sent.",
        }

    def _error(self, correlation_id=None):
        err = dict(_ERROR)
        err["error"] = dict(_ERROR["error"])
        err["error"]["correlation_id"] = correlation_id
        err["error"]["detail"] = {
            "integration_status": "UNINTEGRATED",
            "verification_status": "UNKNOWN",
            "service": self.service_name,
        }
        return err


class SAILAdapter(_UnintegratedAdapter):
    """Governance authority adapter. Dreamweaver never authorizes itself;
    it asks SAIL. SAIL is UNINTEGRATED in Genesis, so every
    authorization request is DENIED (fail closed)."""

    service_name = "sail"

    def request_authorization(self, principal_id, capability, resource_scope,
                              correlation_id=None):
        return {
            **self._error(correlation_id),
            "decision": "DENIED",
            "reason": "SAIL adapter UNINTEGRATED; authorization unavailable.",
        }

    def check_lease(self, lease_id, correlation_id=None):
        return {**self._error(correlation_id), "lease_valid": False}


class SynapseAdapter(_UnintegratedAdapter):
    """Evidence ledger adapter. Dreamweaver records nothing in Synapse
    in Genesis; its local audit log is a local copy only."""

    service_name = "synapse-ledger"

    def record_event(self, event_type, payload, correlation_id=None):
        return {**self._error(correlation_id), "recorded": False}

    def verify_evidence(self, evidence_reference, correlation_id=None):
        return {**self._error(correlation_id),
                "verification_status": "UNKNOWN", "verified": False}


class RalphAdapter(_UnintegratedAdapter):
    """Build factory adapter. Handoff packages are proposals only; the
    adapter cannot submit them to Ralph5Ultra in Genesis."""

    service_name = "ralph5ultra"

    def submit_handoff(self, package, correlation_id=None):
        return {**self._error(correlation_id),
                "submitted": False,
                "reason": "Ralph adapter UNINTEGRATED; handoff is a proposal only."}
