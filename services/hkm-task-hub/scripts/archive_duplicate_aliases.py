"""Archive only provably duplicate, freshly imported inbox tasks; preserve audit and canonical legacy tasks."""
from __future__ import annotations
import argparse
import json
from uuid import uuid4
from sqlalchemy import select
from hkm_task_hub.auth import Principal
from hkm_task_hub.store import Audit, Task, TaskStore, utcnow

def run(apply=False):
    import os
    db = TaskStore(os.environ["HKM_DATABASE_URL"])
    observed = []
    with db.Session.begin() as session:
        originals = session.execute(select(Task).where(Task.source_system == "hkm_agentenfirma")).scalars().all()
        for original in originals:
            external = session.execute(select(Task).where(
                Task.source_system == "hkm_reconciled",
                Task.source_ref == "id:" + original.source_ref
            )).scalar_one_or_none()
            if not external: continue
            if external.id == original.id:
                raise RuntimeError("Cannot self-archive")
            if external.status not in {"inbox", "archived"} or external.sensitivity != "LOCAL_ONLY":
                raise RuntimeError("Duplicate has non-inbox state; manual review required")
            if original.title.casefold().strip() != external.title.casefold().strip():
                raise RuntimeError("Title mismatch; manual review required")
            observed.append({"source_id": original.source_ref,
                             "canonical_id": original.id, "duplicate_id": external.id})
            if apply and external.status == "inbox":
                external.status = "archived"
                external.attention = "seen"
                external.description += "\nSuperseded by canonical legacy task: " + original.id
                external.version += 1
                external.updated_at = utcnow()
                session.add(Audit(id=str(uuid4()), task_id=external.id,
                    actor="source_reconciliation", action="alias_archived",
                    details={"canonical_task_id": original.id, "source_id": original.source_ref},
                    created_at=utcnow()))
        if apply and len(observed) != 56:
            raise RuntimeError("Expected exactly 56 validated duplicates; no changes committed.")
    print(json.dumps({"apply": apply, "matched_exact": len(observed),
                      "archived_source": "hkm_reconciled",
                      "canonical_preserved": "hkm_agentenfirma",
                      "external_records_deleted": 0,
                      "audit_added": apply, "status": "PASS"}))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    run(p.parse_args().apply)
