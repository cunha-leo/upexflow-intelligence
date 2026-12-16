"""Read-only diagnostics monitoring from privacy-safe aggregate snapshots.

The legacy workflow remains the owner of intake, AI analysis, PDF generation,
delivery and retention. This module never copies names, emails, phones, consent,
answers or PDF references.
"""
from datetime import datetime,timezone

def get(path,query,db):
    if path != "/api/diagnostics/aggregate":
        return None
    rows=db("""SELECT summary,generated_at FROM diagnostics.aggregate_snapshots
               WHERE snapshot_key='global' LIMIT 1""")
    if not rows:
        return 200,{"source":"diagnostics_aggregate_snapshot",
                    "available":False,"legacy_worker_required":True,
                    "reason":"no_aggregate_imported"}
    row=rows[0]
    at=row.get("generated_at")
    age=None
    if isinstance(at,datetime):
        age=round(max(0,(datetime.now(timezone.utc)-at).total_seconds())/3600,1)
    return 200,{"source":"diagnostics_aggregate_snapshot","available":True,
                "live":False,"legacy_worker_required":True,
                "summary":row.get("summary") or {},
                "generated_at":at,"age_hours":age,
                "note":"Contagens sem dados pessoais. Motor de diagnósticos ainda no legado."}
