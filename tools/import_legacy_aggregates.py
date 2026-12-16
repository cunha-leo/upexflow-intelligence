"""Import sanitized legacy aggregates from stdin into isolated PostgreSQL.

Never ingests visitor records. Requires DATABASE_URL in new Intelligence app.
"""
import os,sys,json,re
from datetime import datetime
import psycopg
MAX_INPUT=600000

def load(data,dsn):
    if not isinstance(data,list) or len(data)>200:
        raise ValueError("invalid_snapshot_batch")
    clean=[]
    for row in data:
        if not isinstance(row,dict):raise ValueError("invalid_snapshot")
        key=row.get("campaign_key")
        if not isinstance(key,str) or not re.fullmatch(r"[a-z0-9_-]{3,90}",key):
            raise ValueError("invalid_campaign_key")
        days=row.get("window_days")
        if days not in (1,3,7,14):raise ValueError("invalid_days")
        for field in ("summary","radar"):
            obj=row.get(field)
            if not isinstance(obj,dict) or any(type(v) not in (int,float) or v<0 for v in obj.values()):
                raise ValueError("invalid_aggregate")
        if not isinstance(row.get("by_day"),list):raise ValueError("invalid_daily")
        clean.append(row)
    with psycopg.connect(dsn) as db:
        with db.cursor() as cur:
            for row in clean:
                cur.execute("""
                    INSERT INTO marketing.legacy_scope_snapshots
                    (campaign_key,window_since,window_days,generated_at,saved_at,summary,by_day,radar)
                    VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb)
                    ON CONFLICT(campaign_key,window_since,window_days)
                    DO UPDATE SET generated_at=EXCLUDED.generated_at,
                        saved_at=EXCLUDED.saved_at,summary=EXCLUDED.summary,
                        by_day=EXCLUDED.by_day,radar=EXCLUDED.radar
                """, (row["campaign_key"],row["window_since"],row["window_days"],
                      row.get("generated_at"),row.get("saved_at"),
                      json.dumps(row["summary"]),json.dumps(row["by_day"]),json.dumps(row["radar"])))
    return len(clean)

if __name__=="__main__":
    raw=sys.stdin.buffer.read(MAX_INPUT+1)
    if len(raw)>MAX_INPUT:raise ValueError("oversize_snapshots")
    print(json.dumps({"snapshots_imported":load(json.loads(raw),os.environ["DATABASE_URL"])}))
