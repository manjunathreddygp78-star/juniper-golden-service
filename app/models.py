import uuid
from sqlalchemy import (
    Column, Integer, String, Date, DateTime, JSON,
    UniqueConstraint, Index, func
)
from app.database import Base


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(String(100), nullable=False)
    source_member_id = Column(String(100), nullable=False)
    golden_id = Column(String(36), nullable=False, default=lambda: str(uuid.uuid4()))

    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    sex = Column(String(10))
    birth_year = Column(Integer)
    preferred_language = Column(String(20))
    phone = Column(String(30))
    care_manager = Column(String(100))
    risk_level = Column(String(30))
    open_gaps = Column(JSON, nullable=False, default=list)
    last_contact_at = Column(DateTime(timezone=True))
    last_contact_outcome = Column(String(50))
    outreach_consent = Column(String(20), nullable=False)
    enrollment_status = Column(String(30), nullable=False)
    snapshot_date = Column(Date, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "source_member_id", name="uq_member_source_per_tenant"),
        Index("ix_member_tenant_care_manager", "tenant_id", "care_manager"),
    )


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(String(100), nullable=False)
    source_member_id = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False)
    service_date = Column(Date, nullable=False)
    received_date = Column(Date, nullable=False)
    note = Column(String(100), nullable=False)
    claim_key = Column(String(64), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "claim_key", name="uq_claim_idempotency"),
        Index("ix_claim_tenant_member", "tenant_id", "source_member_id"),
    )


class OutreachOutcome(Base):
    __tablename__ = "outreach_outcomes"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(String(100), nullable=False)
    source_member_id = Column(String(100), nullable=False)
    outcome = Column(String(50), nullable=False)
    notes = Column(String(1000))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_outcome_tenant_member", "tenant_id", "source_member_id"),
    )


class IdentityQuarantine(Base):
    __tablename__ = "identity_quarantine"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(String(100), nullable=False)
    source_member_id = Column(String(100), nullable=False)
    candidate_source_member_id = Column(String(100))
    reason = Column(String(500), nullable=False)
    status = Column(String(30), nullable=False, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
