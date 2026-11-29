"""Dreamweaver API — FastAPI application.

Endpoints:
- GET /health, GET /api/v1/version
- POST /api/v1/designs, GET /api/v1/designs, GET /api/v1/designs/{id}
- POST /api/v1/designs/{id}/validate, POST /api/v1/designs/{id}/handoff
- GET /api/v1/registry/projects, GET /api/v1/registry/capabilities
- GET /api/v1/alir/status

Errors use the INTEGRATION_CONTRACT.md section 6 error envelope.
All operations are local and offline. No endpoint performs a
privileged action: handoff packages are proposals only.
"""

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import ALIR_VERSION, CONTRACT_VERSION, __version__
from .audit import utc_now
from .db import get_session
from .core.design_session import (
    create_design,
    design_to_dict,
    handoff_design,
    validate_design,
)
from .db import Design, HandoffPackage
from .integrations.adapters import RalphAdapter, SAILAdapter, SynapseAdapter
from .integrations.alir_client import ALIRClient
from .integrations.registry import (
    list_capabilities,
    list_projects,
    seed_registry,
)


def _session_factory():
    return get_session()


_alir = ALIRClient(session_factory=_session_factory)


def get_alir() -> ALIRClient:
    return _alir


def _error_response(status: int, code: str, message: str, correlation_id: str,
                    detail: dict | None = None):
    return JSONResponse(
        status_code=status,
        content={
            "envelope_version": "1.0",
            "kind": "ERROR",
            "error": {
                "code": code,
                "message": message,
                "retryable": False,
                "correlation_id": correlation_id,
                "detail": detail or {},
            },
        },
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    session = get_session()
    try:
        seed_registry(session)
    finally:
        session.close()
    yield


app = FastAPI(title="Dreamweaver", version=__version__, lifespan=lifespan)


@app.middleware("http")
async def _correlation(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())
    request.state.correlation_id = correlation_id
    response = await call_next(request)
    response.headers["X-Correlation-Id"] = correlation_id
    return response


class CreateDesignRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=10000)
    project_id: str = Field(default="NEW-PROJECT", max_length=128)
    requested_by: str = Field(default="human:sean", max_length=128)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "dreamweaver",
        "version": __version__,
        "alir_version": ALIR_VERSION,
        "contract_version": CONTRACT_VERSION,
        "integration_status": "UNINTEGRATED",
        "offline": True,
    }


@app.get("/api/v1/version")
def version():
    return {
        "service": "dreamweaver",
        "version": __version__,
        "alir_version": ALIR_VERSION,
        "contract_version": CONTRACT_VERSION,
        "providers": get_alir().availability(),
    }


@app.get("/api/v1/alir/status")
def alir_status():
    return {
        "alir_version": ALIR_VERSION,
        "providers": get_alir().availability(),
        "note": "Foundation Models / Core ML / Vision / Speech are stubs on "
                "this host (UNAVAILABLE_NO_HARDWARE). DeterministicProvider is live.",
    }


@app.post("/api/v1/designs", status_code=201)
def create_design_endpoint(payload: CreateDesignRequest, request: Request):
    session = get_session()
    try:
        design = create_design(
            session,
            objective=payload.objective,
            project_id=payload.project_id,
            requested_by=payload.requested_by,
            alir=get_alir(),
            correlation_id=request.state.correlation_id,
        )
        return design_to_dict(design)
    except ValueError as exc:
        return _error_response(422, "VALIDATION_FAILED", str(exc),
                               request.state.correlation_id)
    finally:
        session.close()


@app.get("/api/v1/designs")
def list_designs():
    session = get_session()
    try:
        designs = session.query(Design).order_by(Design.id).all()
        return [design_to_dict(d) for d in designs]
    finally:
        session.close()


@app.get("/api/v1/designs/{design_id}")
def get_design(design_id: str, request: Request):
    session = get_session()
    try:
        design = session.query(Design).filter_by(design_id=design_id).first()
        if design is None:
            return _error_response(404, "NOT_FOUND",
                                   f"design '{design_id}' not found",
                                   request.state.correlation_id)
        return design_to_dict(design)
    finally:
        session.close()


@app.post("/api/v1/designs/{design_id}/validate")
def validate_design_endpoint(design_id: str, request: Request):
    session = get_session()
    try:
        design = session.query(Design).filter_by(design_id=design_id).first()
        if design is None:
            return _error_response(404, "NOT_FOUND",
                                   f"design '{design_id}' not found",
                                   request.state.correlation_id)
        return validate_design(session, design, requested_by="human:sean")
    finally:
        session.close()


@app.post("/api/v1/designs/{design_id}/handoff", status_code=201)
def handoff_design_endpoint(design_id: str, request: Request):
    session = get_session()
    try:
        design = session.query(Design).filter_by(design_id=design_id).first()
        if design is None:
            return _error_response(404, "NOT_FOUND",
                                   f"design '{design_id}' not found",
                                   request.state.correlation_id)
        package = handoff_design(session, design, requested_by="human:sean")
        # The Ralph adapter is UNINTEGRATED: the package is a proposal
        # only. Record that fact in the response, honestly.
        adapter = RalphAdapter()
        submission = adapter.submit_handoff(package, request.state.correlation_id)
        return {
            "package": package,
            "submission": submission,
            "note": "Handoff package is a PROPOSAL. It was not submitted to "
                    "Ralph5Ultra: the Ralph adapter is UNINTEGRATED.",
        }
    finally:
        session.close()


@app.get("/api/v1/registry/projects")
def registry_projects():
    session = get_session()
    try:
        return list_projects(session)
    finally:
        session.close()


@app.get("/api/v1/registry/capabilities")
def registry_capabilities(q: str | None = Query(default=None)):
    session = get_session()
    try:
        caps = list_capabilities(session)
        if q:
            lowered = q.lower()
            caps = [c for c in caps
                    if lowered in c["capability"].lower()
                    or lowered in c["description"].lower()]
        return caps
    finally:
        session.close()


@app.get("/api/v1/integrations/status")
def integrations_status():
    return {
        "sail": SAILAdapter().status(),
        "synapse": SynapseAdapter().status(),
        "ralph": RalphAdapter().status(),
    }
