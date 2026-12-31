import hashlib
import json
from datetime import date
from pathlib import Path

from app.models import Claim, Member


def generate_claim_key(tenant_id, record):
    identity = {
        "tenant_id": tenant_id,
        "member_id": record["member_id"],
        "code": record["code"],
        "service_date": record["service_date"],
        "received_date": record["received_date"],
        "note": record["note"],
    }

    raw = json.dumps(identity, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def ingest_claims(file_path, db, tenant_id):
    if not tenant_id:
        raise ValueError("tenant_id is required")

    payload = json.loads(
        Path(file_path).read_text(encoding="utf-8")
    )

    inserted = 0
    unchanged = 0
    gaps_closed = 0

    try:
        for record in payload["data"]:
            claim_key = generate_claim_key(tenant_id, record)

            existing = (
                db.query(Claim)
                .filter_by(
                    tenant_id=tenant_id,
                    claim_key=claim_key,
                )
                .first()
            )

            if existing:
                unchanged += 1
                continue

            service_date = date.fromisoformat(record["service_date"])
            received_date = date.fromisoformat(record["received_date"])

            claim = Claim(
                tenant_id=tenant_id,
                source_member_id=record["member_id"],
                code=record["code"],
                service_date=service_date,
                received_date=received_date,
                note=record["note"],
                claim_key=claim_key,
            )
            db.add(claim)

            if record["note"] == "closes_gap":
                member = (
                    db.query(Member)
                    .filter_by(
                        tenant_id=tenant_id,
                        source_member_id=record["member_id"],
                    )
                    .first()
                )

                if member and record["code"] in (member.open_gaps or []):
                    member.open_gaps = [
                        gap for gap in member.open_gaps
                        if gap != record["code"]
                    ]
                    gaps_closed += 1

            inserted += 1

        db.commit()

        return {
            "processed": len(payload["data"]),
            "inserted": inserted,
            "unchanged": unchanged,
            "gaps_closed": gaps_closed,
        }

    except Exception:
        db.rollback()
        raise
