"""Design session — persistence and lifecycle of one design.

States: DRAFT -> VALIDATED -> HANDED_OFF. Transitions are
deterministic and recorded in the local audit log. A design is never
deleted; corrections are new versions (new design records).
"""

import uuid

from ..audit import append_audit, utc_now
from ..db import Design, HandoffPackage
from .architecture_engine import build_handoff_package, run_design_pipeline, run_validation


def next_design_id(session) -> str:
    count = session.query(Design).count()
    return f"DW-{count + 1:03d}"


def create_design(session, objective: str, project_id: str,
                  requested_by: str, alir, correlation_id: str) -> Design:
    result = run_design_pipeline(session, objective, project_id, alir, correlation_id)
    now = utc_now()
    design = Design(
        design_id=next_design_id(session),
        project_id=project_id,
        objective=objective,
        requested_by=requested_by,
        status="DRAFT",
        requirements=result["requirements"],
        architecture=result["architecture"],
        reuse_analysis=result["reuse_analysis"],
        validation=None,
        created_at=now,
        updated_at=now,
    )
    session.add(design)
    session.commit()
    append_audit(session, "DESIGN_CREATED", requested_by, design.design_id,
                 evidence_reference=f"alir:{result['alir_status']}")
    return design


def validate_design(session, design: Design, requested_by: str) -> dict:
    validation = run_validation(session, design.architecture)
    design.validation = validation
    design.status = "VALIDATED"
    design.updated_at = utc_now()
    session.commit()
    append_audit(session, "DESIGN_VALIDATED", requested_by, design.design_id,
                 evidence_reference=f"passed:{validation['passed']}")
    return validation


def handoff_design(session, design: Design, requested_by: str) -> dict:
    package = build_handoff_package(
        {
            "design_id": design.design_id,
            "project_id": design.project_id,
            "requirements": design.requirements,
            "architecture": design.architecture,
            "reuse_analysis": design.reuse_analysis,
        },
        design.validation,
    )
    record = HandoffPackage(
        design_id=design.design_id,
        package_version="1.0.0",
        package=package,
        status="PROPOSAL",
        created_at=utc_now(),
    )
    session.add(record)
    design.status = "HANDED_OFF"
    design.updated_at = utc_now()
    session.commit()
    append_audit(session, "HANDOFF_CREATED", requested_by, design.design_id,
                 evidence_reference="ralph:UNINTEGRATED")
    return package


def design_to_dict(design: Design) -> dict:
    return {
        "design_id": design.design_id,
        "project_id": design.project_id,
        "objective": design.objective,
        "requested_by": design.requested_by,
        "status": design.status,
        "requirements": design.requirements,
        "architecture": design.architecture,
        "reuse_analysis": design.reuse_analysis,
        "validation": design.validation,
        "created_at": design.created_at,
        "updated_at": design.updated_at,
    }
