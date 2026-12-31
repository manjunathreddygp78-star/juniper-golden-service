import os

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text, or_

from app.database import engine, get_db
from app.models import Member, OutreachOutcome
from app.schemas import (
    MemberResponse,
    MemberListResponse,
    OutreachOutcomeCreate,
)
from app.database import Base
from app import models

Base.metadata.create_all(bind=engine)
app = FastAPI(
    title="Juniper Golden Record Service",
    description="Idempotent ingest-and-merge service for ACO member records",
    version="1.0.0",
)
Base.metadata.create_all(bind=engine)

# Demo tenant is configured by the server, not supplied by the API caller.
TENANT_ID = os.getenv("TENANT_ID", "juniper-hills-aco")


@app.get("/")
def root():
    return {
        "service": "Juniper Golden Record Service",
        "status": "running",
    }


@app.get("/healthz")
def health_check():
    return {"status": "healthy"}


@app.get("/readyz")
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


@app.get(
    "/v1/members/{member_id}",
    response_model=MemberResponse,
)
def get_member(
    member_id: str,
    db: Session = Depends(get_db),
):
    member = (
        db.query(Member)
        .filter_by(
            tenant_id=TENANT_ID,
            source_member_id=member_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=404,
            detail="Member not found",
        )

    return member


@app.get(
    "/v1/members",
    response_model=MemberListResponse,
)
def search_members(
    care_manager: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Member).filter(
        Member.tenant_id == TENANT_ID
    )

    if care_manager:
        query = query.filter(
            Member.care_manager == care_manager
        )

    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Member.first_name.ilike(term),
                Member.last_name.ilike(term),
                Member.source_member_id.ilike(term),
            )
        )

    total = query.count()

    items = (
        query.order_by(Member.last_name, Member.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {"total": total, "items": items}


@app.get("/v1/worklists/{care_manager}")
def get_worklist(
    care_manager: str,
    db: Session = Depends(get_db),
):
    members = (
        db.query(Member)
        .filter(
            Member.tenant_id == TENANT_ID,
            Member.care_manager == care_manager,
            Member.outreach_consent == "granted",
            Member.enrollment_status == "active",
        )
        .all()
    )

    eligible = [
        member for member in members
        if member.open_gaps
    ]

    risk_weights = {
        "Very High": 40,
        "High": 30,
        "Moderate": 20,
        "Low": 10,
    }

    def priority_score(member):
        return (
            risk_weights.get(member.risk_level, 0)
            + len(member.open_gaps) * 5
        )

    eligible.sort(
        key=lambda member: (
            -priority_score(member),
            member.last_contact_at is not None,
            member.last_contact_at,
        )
    )

    return {
        "care_manager": care_manager,
        "total": len(eligible),
        "priority_rule": "Risk weight plus 5 points per open gap; never-contacted members are prioritized on ties.",
        "items": [
            {
                "member": MemberResponse.model_validate(member),
                "priority_score": priority_score(member),
            }
            for member in eligible
        ],
    }


@app.post(
    "/v1/members/{member_id}/outcomes",
    status_code=201,
)
def create_outreach_outcome(
    member_id: str,
    payload: OutreachOutcomeCreate,
    db: Session = Depends(get_db),
):
    member = (
        db.query(Member)
        .filter_by(
            tenant_id=TENANT_ID,
            source_member_id=member_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=404,
            detail="Member not found",
        )

    outcome = OutreachOutcome(
        tenant_id=TENANT_ID,
        source_member_id=member_id,
        outcome=payload.outcome,
        notes=payload.notes,
    )

    db.add(outcome)

    member.last_contact_outcome = payload.outcome

    from datetime import datetime, timezone
    member.last_contact_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(outcome)

    return {
        "id": outcome.id,
        "source_member_id": outcome.source_member_id,
        "outcome": outcome.outcome,
        "notes": outcome.notes,
        "created_at": outcome.created_at,
    }
