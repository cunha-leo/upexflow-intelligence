"""One-shot privacy-safe aggregate sync; execute only on the authorized VPS.

Reads only aggregate values from three existing product databases. Writes into
the new Intelligence DB. Never copies visit_id, xcod, emails, buyers or
transaction identifiers. No service, job, or process remains after execution.
"""
import json
import re
import subprocess
import sys
from datetime import date,datetime

SOURCES=("mapa_analytics","trade_analytics","pressopen_analytics")
REGEX=re.compile(r"^[A-Za-z0-9_.-]{1,120}$")
SELECT="""
SELECT row_to_json(d)
FROM (
  SELECT campaign::text AS campaign_key,
         (happened_at AT TIME ZONE 'America/Sao_Paulo')::date AS event_day,
         COUNT(DISTINCT visit_id) FILTER (WHERE event='page_view')::integer AS page_view_visits,
         COUNT(DISTINCT visit_id) FILTER (WHERE event='cta_click')::integer AS cta_visits,
         COUNT(DISTINCT visit_id) FILTER (WHERE event='checkout_click')::integer AS checkout_visits,
         COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_25')::integer AS scroll_25_visits,
         COUNT(DISTINCT visit_id) FILTER (WHERE event='app_interest_click')::integer AS app_interest_visits,
         COUNT(*)::integer AS events_total,
         MAX(happened_at) AS max_event_at
  FROM public.analytics_events
  WHERE happened_at >= NOW() - INTERVAL '31 days'
    AND campaign <> ''
  GROUP BY campaign, (happened_at AT TIME ZONE 'America/Sao_Paulo')::date
  ORDER BY event_day DESC,events_total DESC
  LIMIT 4000
) d;
"""


def container(name):
    result=subprocess.run(["docker","ps","-q","--filter","name="+name],
                          capture_output=True,text=True,check=True,timeout=10)
    ids=result.stdout.splitlines()
    if len(ids)!=1:
        raise RuntimeError("Expected exactly one container for "+name)
    return ids[0]


def psql(db_container,db_name,sql):
    cmd=["docker","exec","-i","-u","postgres",db_container,
         "psql","-X","-A","-t","-v","ON_ERROR_STOP=1",
         "-U","postgres","-d",db_name]
    return subprocess.run(cmd,input=sql,text=True,capture_output=True,
                          timeout=35,check=True).stdout


def quote(value):
    return "'"+value.replace("'","''")+"'"


def read_source(db_container,name):
    lines=psql(db_container,name,SELECT).splitlines()
    rows=[]
    for raw in lines:
        if not raw.strip():continue
        row=json.loads(raw)
        campaign=row.get("campaign_key")
        if not isinstance(campaign,str) or not REGEX.fullmatch(campaign):
            continue
        day=date.fromisoformat(str(row["event_day"]))
        timestamp=datetime.fromisoformat(str(row["max_event_at"]).replace("Z","+00:00"))
        nums=[]
        for k in ("page_view_visits","cta_visits","checkout_visits",
                  "scroll_25_visits","app_interest_visits","events_total"):
            v=row.get(k)
            if type(v) is not int or not 0<=v<10_000_000:
                raise ValueError("Invalid aggregate measure")
            nums.append(v)
        rows.append((name,campaign,day.isoformat(),*nums,timestamp.isoformat()))
    return rows


def main(apply=False):
    source=container("projects_upexflow_products-db")
    target=container("ai-hub_intelligence-db")
    rows=[]
    for db in SOURCES:
        batch=read_source(source,db)
        rows.extend(batch)
        print(db,"day-campaign aggregates",len(batch),flush=True)
    if not rows:
        print("No aggregates to import")
        return
    if not apply:
        print("Dry run: total",len(rows),"aggregates. No changes.")
        return
    values=[]
    for r in rows:
        values.append("("+",".join([quote(r[0]),quote(r[1]),quote(r[2])] +
                 [str(v) for v in r[3:9]]+[quote(r[9])]) + ")")
    query="""BEGIN;
    INSERT INTO marketing.external_daily_aggregates
      (source_db,campaign_key,event_day,page_view_visits,cta_visits,
       checkout_visits,scroll_25_visits,app_interest_visits,events_total,max_event_at)
    VALUES """ + ",\n".join(values) + """
    ON CONFLICT (source_db,campaign_key,event_day) DO UPDATE SET
      page_view_visits=EXCLUDED.page_view_visits,
      cta_visits=EXCLUDED.cta_visits,
      checkout_visits=EXCLUDED.checkout_visits,
      scroll_25_visits=EXCLUDED.scroll_25_visits,
      app_interest_visits=EXCLUDED.app_interest_visits,
      events_total=EXCLUDED.events_total,
      max_event_at=EXCLUDED.max_event_at,
      synced_at=NOW();
    COMMIT;"""
    psql(target,"intelligence",query)
    print("Applied",len(rows),"privacy-safe aggregates; no original raw events copied.")


if __name__=="__main__":
    main(apply="--apply" in sys.argv)
