import json
from datetime import date, datetime
from pathlib import Path

from app.models import Member


def parse_datetime(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def ingest_members(file_path: str, db, tenant_id: str):
    if not tenant_id:
        raise ValueError("tenant_id is required")

    payload = json.loads(
        Path(file_path).read_text(encoding="utf-8")
    )

    snapshot_date = date.fromisoformat(payload["snapshot_date"])
    records = payload["data"]

    inserted = 0
    updated = 0
    unchanged = 0
    seen_ids = set()

    try:
        for record in records:
            source_id = record["member_id"]

            if source_id in seen_ids:
                raise ValueError(f"Duplicate source ID in file: {source_id}")

            seen_ids.add(source_id)

            values = {
                "first_name": record["first_name"],
                "last_name": record["last_name"],
                "sex": record.get("sex"),
                "birth_year": record.get("birth_year"),
                "preferred_language": record.get("preferred_language"),
                "phone": record.get("phone"),
                "care_manager": record.get("care_manager"),
                "risk_level": record.get("risk_level"),
                "open_gaps": record.get("open_gaps", []),
                "last_contact_at": parse_datetime(record.get("last_contact_at")),
                "last_contact_outcome": record.get("last_contact_outcome"),
                "outreach_consent": record["outreach_consent"],
                "enrollment_status": record["enrollment_status"],
                "snapshot_date": snapshot_date,
            }

            member = (
                db.query(Member)
                .filter_by(
                    tenant_id=tenant_id,
                    source_member_id=source_id,
                )
                .first()
            )

            if member is None:
                member = Member(
                    tenant_id=tenant_id,
                    source_member_id=source_id,
                    **values,
                )
                db.add(member)
                inserted += 1
            else:
                changed = any(
                    getattr(member, key) != value
                    for key, value in values.items()
                )

                if changed:
                    for key, value in values.items():
                        setattr(member, key, value)
                    updated += 1
                else:
                    unchanged += 1

        db.commit()

        return {
            "file": file_path,
            "processed": len(records),
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
        }

    except Exception:
        db.rollback()
        raise
