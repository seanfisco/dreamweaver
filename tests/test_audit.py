"""Audit log tests — append-only, hash-chained, tamper-evident."""

from dreamweaver.audit import append_audit, verify_audit_chain
from dreamweaver.db import AuditRecord


def test_audit_chain_verifies(db_session):
    append_audit(db_session, "DESIGN_CREATED", "human:sean", "DW-001")
    append_audit(db_session, "DESIGN_VALIDATED", "human:sean", "DW-001")
    result = verify_audit_chain(db_session)
    assert result["valid"] is True
    assert result["checked"] == 2


def test_audit_chain_genesis_hash(db_session):
    rec = append_audit(db_session, "DESIGN_CREATED", "human:sean", "DW-001")
    assert rec.previous_hash == "0" * 64
    assert len(rec.event_hash) == 64


def test_audit_tamper_detected(db_session):
    append_audit(db_session, "DESIGN_CREATED", "human:sean", "DW-001")
    append_audit(db_session, "DESIGN_VALIDATED", "human:sean", "DW-001")
    first = db_session.query(AuditRecord).order_by(AuditRecord.id).first()
    first.event_type = "TAMPERED"
    db_session.commit()
    result = verify_audit_chain(db_session)
    assert result["valid"] is False
    assert result["broken_at"] == first.event_id


def test_audit_records_are_append_only(db_session):
    rec = append_audit(db_session, "DESIGN_CREATED", "human:sean", "DW-001")
    # No update/delete API exists on the audit module: the only write
    # path is append_audit. Verify the module exposes no mutating helper.
    import dreamweaver.audit as audit_module
    public = [n for n in dir(audit_module) if not n.startswith("_")]
    assert "delete_audit" not in public
    assert "update_audit" not in public
    assert "rewrite_audit" not in public
