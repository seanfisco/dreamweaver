"""Append-only, hash-chained local audit log (CONTRACTS.md section 5).

Corrections are new records, never rewrites. This is Dreamweaver's own
operational audit trail; it is NOT a shared ledger. When the Synapse
adapter is integrated, these records are also recorded as Synapse
events (INTEGRATION_CONTRACT.md section 8); until then the Synapse
adapter is UNINTEGRATED and the local log is the only copy — a fact
that is recorded, not hidden.
"""

import uuid
from datetime import datetime, timezone

from .canonical import sha256_hex
from .db import AuditRecord

GENESIS_HASH = "0" * 64


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def append_audit(session, event_type: str, actor_id: str, subject_id: str,
                 evidence_reference: str | None = None) -> AuditRecord:
    last = session.query(AuditRecord).order_by(AuditRecord.id.desc()).first()
    previous_hash = last.event_hash if last else GENESIS_HASH
    record = AuditRecord(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        actor_id=actor_id,
        subject_id=subject_id,
        evidence_reference=evidence_reference,
        previous_hash=previous_hash,
        event_hash="",
        created_at=utc_now(),
    )
    payload = {
        "event_id": record.event_id,
        "event_type": event_type,
        "actor_id": actor_id,
        "subject_id": subject_id,
        "evidence_reference": evidence_reference,
        "previous_hash": previous_hash,
        "created_at": record.created_at,
    }
    record.event_hash = sha256_hex(payload)
    session.add(record)
    session.commit()
    return record


def verify_audit_chain(session) -> dict:
    """Recompute every hash and link. Returns {valid, checked, broken_at}."""
    records = session.query(AuditRecord).order_by(AuditRecord.id).all()
    previous_hash = GENESIS_HASH
    for rec in records:
        payload = {
            "event_id": rec.event_id,
            "event_type": rec.event_type,
            "actor_id": rec.actor_id,
            "subject_id": rec.subject_id,
            "evidence_reference": rec.evidence_reference,
            "previous_hash": rec.previous_hash,
            "created_at": rec.created_at,
        }
        if rec.previous_hash != previous_hash:
            return {"valid": False, "checked": len(records), "broken_at": rec.event_id}
        if sha256_hex(payload) != rec.event_hash:
            return {"valid": False, "checked": len(records), "broken_at": rec.event_id}
        previous_hash = rec.event_hash
    return {"valid": True, "checked": len(records), "broken_at": None}
