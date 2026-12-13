"""HUB07: read-only dashboard of diagnostic submissions in EXISTING PostgreSQL.

Different logical schema and dedicated reader role, not another PostgreSQL instance.
Never fall back to MAPA/Trade analytics credentials or fabricate zero metrics.
"""
from pathlib import Path
import os
import psycopg2
from psycopg2.extras import RealDictCursor

ALLOWED_DAYS = (7, 30, 90)


def _connect():
    host = os.environ.get("DIAGNOSTICS_DB_HOST", "").strip()
    dbname = os.environ.get("DIAGNOSTICS_DB_NAME", "").strip()
    user = os.environ.get("DIAGNOSTICS_DB_USER", "").strip()
    secret_file = os.environ.get("DIAGNOSTICS_DB_PASSWORD_FILE", "").strip()
    # No sharing existing campaign reader or analytics role.
    if not host or not dbname or not user or not secret_file:
        raise RuntimeError("diagnostics source is not configured")
    if user == os.environ.get("INTELLIGENCE_DB_USER") or user in (
        "mapa_analytics_app", "trade_analytics_app", "upexflow_intelligence_reader"
    ):
        raise RuntimeError("diagnostics requires a dedicated reader")
    path = Path(secret_file)
    if not path.is_file() or path.stat().st_size > 4096:
        raise RuntimeError("diagnostics credential is unavailable")
    password = path.read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError("empty diagnostics credential")
    return psycopg2.connect(
        host=host, database=dbname, user=user, password=password,
        port=int(os.environ.get("DIAGNOSTICS_DB_PORT", "5432")),
        connect_timeout=4, application_name="upexflow-diagnostics-readonly"
    )


def query_summary(days, connect=_connect):
    if isinstance(days, bool) or days not in ALLOWED_DAYS:
        raise ValueError("invalid diagnostics window")
    connection = connect()
    try:
        connection.set_session(readonly=True, autocommit=False)
        with connection.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout='4000ms'")
            cur.execute("""
                SELECT COUNT(*)::int AS total
                FROM upex_diagnostics.submissions
                WHERE created_at >= NOW()- (%s::int * INTERVAL '1 day')
                  AND status <> 'withdrawn'
            """, (days,))
            totals = dict(cur.fetchone())
            cur.execute("""
                SELECT
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='analysis_generated')::int AS analyzed,
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='pdf_generated')::int AS pdfs,
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='email_accepted')::int AS emailed,
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='desk_accepted')::int AS desk,
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='appointment_confirmed')::int AS booked,
                  COUNT(DISTINCT e.submission_id) FILTER (
                    WHERE e.event_type='demo_started')::int AS demos
                FROM upex_diagnostics.events e
                JOIN upex_diagnostics.submissions s ON s.id=e.submission_id
                WHERE s.created_at >= NOW()-(%s::int * INTERVAL '1 day')
                  AND s.status <> 'withdrawn'
            """, (days,))
            totals.update({k: int(v or 0) for k,v in dict(cur.fetchone()).items()})
            cur.execute("""
                SELECT COUNT(*)::int AS pending
                FROM upex_diagnostics.outbox o
                JOIN upex_diagnostics.submissions s ON s.id=o.submission_id
                WHERE s.created_at >= NOW()-(%s::int * INTERVAL '1 day')
                  AND s.status <> 'withdrawn'
                  AND o.state IN ('pending','failed')
            """, (days,))
            totals["pending"] = int(cur.fetchone()["pending"])
            cur.execute("""
                SELECT s.id::text AS id, s.created_at, s.contact_name,
                       s.front, s.status,
                       COALESCE(email.state,'not_queued') AS email_state,
                       COALESCE(desk.state,'not_queued') AS desk_state
                FROM upex_diagnostics.submissions s
                LEFT JOIN upex_diagnostics.outbox email
                  ON email.submission_id=s.id AND email.destination='email'
                LEFT JOIN upex_diagnostics.outbox desk
                  ON desk.submission_id=s.id AND desk.destination='desk'
                WHERE s.created_at >= NOW()-(%s::int * INTERVAL '1 day')
                  AND s.status <> 'withdrawn'
                ORDER BY s.created_at DESC, s.id DESC LIMIT 30
            """, (days,))
            recent = [
                {**row,"created_at":row["created_at"].isoformat()}
                for row in (dict(item) for item in cur.fetchall())
            ]
        connection.commit()
        return {"state":"ok","source":"diagnostics_registry",
                "days":days,"totals":totals,"recent":recent}
    finally:
        connection.close()
