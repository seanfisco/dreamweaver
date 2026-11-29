"""SQLAlchemy models. Local SQLite store only.

Dreamweaver keeps its own operational store. It does NOT create a
ledger, a governance engine, or an identity authority. The local
audit log is a hash-chained append-only record of Dreamweaver's own
actions — a local copy pending Synapse integration, never a competing
shared ledger (CONTRACTS.md section 8: Synapse is authoritative when
integrated).
"""

import os

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DATABASE_URL, DATA_DIR

Base = declarative_base()


class Design(Base):
    __tablename__ = "designs"
    id = Column(Integer, primary_key=True)
    design_id = Column(String, unique=True, nullable=False)  # DW-001
    project_id = Column(String, nullable=False)
    objective = Column(Text, nullable=False)
    requested_by = Column(String, nullable=False, default="human:sean")
    status = Column(String, nullable=False, default="DRAFT")  # DRAFT|VALIDATED|HANDED_OFF
    requirements = Column(JSON, nullable=False, default=list)
    architecture = Column(JSON, nullable=False, default=dict)
    reuse_analysis = Column(JSON, nullable=False, default=dict)
    validation = Column(JSON, nullable=True)
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)


class HandoffPackage(Base):
    __tablename__ = "handoff_packages"
    id = Column(Integer, primary_key=True)
    design_id = Column(String, nullable=False)
    package_version = Column(String, nullable=False, default="1.0.0")
    package = Column(JSON, nullable=False)
    status = Column(String, nullable=False, default="PROPOSAL")
    created_at = Column(String, nullable=False)


class RegistryProject(Base):
    __tablename__ = "registry_projects"
    id = Column(Integer, primary_key=True)
    project_id = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    responsibility = Column(String, nullable=False)
    version = Column(String, nullable=False, default="1.0.0")
    status = Column(String, nullable=False, default="GENESIS")
    capabilities = Column(JSON, nullable=False, default=list)


class AuditRecord(Base):
    __tablename__ = "audit_records"
    id = Column(Integer, primary_key=True)
    event_id = Column(String, unique=True, nullable=False)
    event_type = Column(String, nullable=False)
    actor_id = Column(String, nullable=False)
    subject_id = Column(String, nullable=False)
    evidence_reference = Column(String, nullable=True)
    previous_hash = Column(String, nullable=False)
    event_hash = Column(String, nullable=False)
    created_at = Column(String, nullable=False)


_engine = None


def get_engine(database_url: str = DATABASE_URL):
    global _engine
    if _engine is None:
        # SQLite cannot create the file if its directory does not exist.
        if database_url.startswith("sqlite:///"):
            path = database_url[len("sqlite:///"):]
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)
        _engine = create_engine(database_url, connect_args={"check_same_thread": False})
    return _engine


def get_session(database_url: str = DATABASE_URL):
    engine = get_engine(database_url)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()
