"""Read-only, exact-campaign scope for the local MAPA Intelligence V3.
No VPS deployment, no writing into analytics/Hotmart/Meta databases.
"""
from datetime import datetime, timezone
from collections import Counter, defaultdict
import json, re, subprocess

CAMPAIGN_T02 = "mapa_criterio_v2_202612"
T02_ADS = ["120252960922250503","120252961125870503","120252961225530503","120252961190100503"]
CAMPAIGN_T03 = "mapa_criterio_t03_202612"
T03_ADS = ["120252999997120503","120253000388110503"]
CAMPAIGN_ADS = {CAMPAIGN_T02:T02_ADS,CAMPAIGN_T03:T03_ADS}
VALID = re.compile(r"^[A-Za-z0-9_.-]{2,100}$")
REMOTE = 'cid=$(docker ps --filter name=projects_upexflow_mapa-analytics -q | head -1); test -n "$cid" || exit 5; docker exec -i "$cid" node --input-type=module -'
JS = """
import pg from 'pg';
import {readFileSync} from 'node:fs';
const campaign=__CAMPAIGN__;
const since=__SINCE__;
const days=__DAYS__;
const xcodes=__XCODES__;
const path=process.env.MAPA_ANALYTICS_DB_PASSWORD_FILE;
if(!path)throw new Error('Missing container secret');
const pool=new pg.Pool({
 host:process.env.MAPA_ANALYTICS_DB_HOST || 'products-db',
 database:process.env.MAPA_ANALYTICS_DB_NAME || 'mapa_analytics',
 user:process.env.MAPA_ANALYTICS_DB_USER || 'mapa_analytics_app',
 password:readFileSync(path,'utf8').trim(),
 port:Number(process.env.MAPA_ANALYTICS_DB_PORT||5432),max:1,connectionTimeoutMillis:3000
});
const c=await pool.connect();
try{
 await c.query('BEGIN READ ONLY');
 await c.query("SET LOCAL statement_timeout = '8500ms'");
 const res=await c.query(
  "SELECT visit_id::text AS visit_id, event, channel, campaign, creative, slot, device, scroll_percent, active_ms, landing_version, happened_at "+
  "FROM analytics_events WHERE campaign=$1 AND happened_at>=GREATEST($2::timestamptz,NOW()-($3::int * interval '1 day')) "+
  "ORDER BY happened_at ASC,id ASC LIMIT 20001",
  [campaign,since,days]);
 const hm=xcodes.length?await c.query(
  "SELECT event_type,xcod AS origin_code,COUNT(*)::int AS events FROM analytics_hotmart_events "+
  "WHERE product_id=9097865 AND xcod=ANY($1::text[]) AND "+
  "occurred_at>=GREATEST($2::timestamptz,NOW()-($3::int * interval '1 day')) "+
  "GROUP BY 1,2 ORDER BY events DESC LIMIT 100",
  [xcodes,since,days]):{rows:[]};
 await c.query('COMMIT');
 process.stdout.write(JSON.stringify({events:res.rows,hotmart:hm.rows,at:new Date().toISOString()}));
}finally{c.release();await pool.end()}
"""

def _parse(iso):
    return datetime.fromisoformat(str(iso).replace("Z","+00:00"))

def query_campaign(campaign, since, days):
    if not VALID.fullmatch(campaign): raise ValueError("Identificador de campanha inválido")
    if days not in (1,3,7,14): raise ValueError("Janela inválida")
    try:
        dt=_parse(since)
        if dt.tzinfo is None: raise ValueError("Timezone obrigatório")
    except (TypeError, ValueError) as e:
        raise ValueError("Marco temporal inválido") from e
    xcodes=["ma"+a for a in CAMPAIGN_ADS.get(campaign,[])]
    code=JS.replace("__CAMPAIGN__",json.dumps(campaign)).replace("__SINCE__",json.dumps(dt.isoformat())).replace("__DAYS__",str(days)).replace("__XCODES__",json.dumps(xcodes))
    # SSH to Boston can be slow to negotiate: a seven-second timeout caused
    # false outages. The local dashboard serves last-good snapshots while this
    # read-only query runs in a single background worker.
    p=subprocess.run(["ssh","-T","-o","BatchMode=yes",
                      "-o","ConnectTimeout=22","-o","ConnectionAttempts=1",
                      "-o","ServerAliveInterval=10","-o","ServerAliveCountMax=2",
                      "upexflow-vps",REMOTE],
                    input=code,capture_output=True,text=True,encoding="utf-8",
                    errors="replace",timeout=43)
    if p.returncode or not p.stdout.lstrip().startswith("{"):
        raise RuntimeError("Consulta privada read-only falhou: "+str(p.returncode))
    result=json.loads(p.stdout)
    events=result.get("events",[])
    if len(events)>=20001: raise RuntimeError("Amostra ultrapassou limite de 20 mil eventos; não exibir métricas parciais.")
    visits={}
    for e in events:
        key=e["visit_id"]
        if key not in visits:
            visits[key]={"visit_id":key,"started_at":e["happened_at"],"channel":e.get("channel",""),
                         "campaign":campaign,"creative":e.get("creative",""),"device":e.get("device","other"),
                         "landing_version":e.get("landing_version",""),"app_interest_click":0,"scroll_100":0,"max_scroll":0,"max_active_ms":0,"checkout_click":0,"exit_seen":0,"engaged_10":0,
                         "engaged_30":0,"scroll_25":0,"scroll_50":0,"scroll_75":0,"scroll_90":0,"arrived":0,
                         "quick_exit":0,"elapsed_ms":0,"exit_active_ms":None,"exited_at":None}
        row=visits[key]
        event=e["event"]
        if event=="page_view": row["arrived"]=1
        if event in ("checkout_click","page_exit","engaged_10","engaged_30","scroll_25","scroll_50","scroll_75","scroll_90","scroll_100","app_interest_click"):
            row[{"page_exit":"exit_seen"}.get(event,event)]=1
        row["max_scroll"]=max(row["max_scroll"],int(e.get("scroll_percent") or 0))
        row["max_active_ms"]=max(row["max_active_ms"],int(e.get("active_ms") or 0))
        if event=="page_exit":
            row["exited_at"]=e["happened_at"]
            row["exit_active_ms"]=int(e.get("active_ms") or 0)
    good=[v for v in visits.values() if v["arrived"]]
    for v in good:
        start=_parse(v["started_at"])
        stop=_parse(v["exited_at"]) if v["exited_at"] else start
        v["elapsed_ms"]=max(0,int((stop-start).total_seconds()*1000))
        v["quick_exit"]=int(bool(v["exit_seen"] and v["exit_active_ms"] is not None
              and v["exit_active_ms"] < 5000 and v["elapsed_ms"]<5000
              and v["max_scroll"]<25 and not v["checkout_click"] and not v["app_interest_click"]))
    summary={"visits":len(good),"quick_exit_observed":sum(v["quick_exit"] for v in good)}
    for k in ("engaged_10","engaged_30","scroll_25","scroll_50","scroll_75","scroll_90","scroll_100","app_interest_click","checkout_click","exit_seen"):
        summary[k]=sum(v[k] for v in good)
    bysource=defaultdict(lambda:{"visits":0,"checkout_click":0,"scroll_50":0})
    daily=defaultdict(lambda:{"visits":0,"checkout_click":0})
    for v in good:
        key=(v["channel"] or "direct_or_unknown",campaign,v["creative"] or "unattributed")
        agg=bysource[key]
        agg["visits"]+=1
        agg["checkout_click"]+=v["checkout_click"]
        agg["scroll_50"]+=v["scroll_50"]
        day=_parse(v["started_at"]).astimezone(__import__("datetime").timezone(__import__("datetime").timedelta(hours=-3))).strftime("%Y-%m-%d")
        daily[day]["visits"]+=1
        daily[day]["checkout_click"]+=v["checkout_click"]
    src=[{"channel":ch,"campaign":ca,"creative":cr,**ag} for (ch,ca,cr),ag in bysource.items()]
    src.sort(key=lambda x:-x["visits"])
    latest=sorted(good,key=lambda x:x["started_at"],reverse=True)[:120]
    ids={v["visit_id"] for v in latest}
    detailed=[{k:e[k] for k in ("visit_id","happened_at","event","slot","scroll_percent","active_ms","device","landing_version")} for e in events if e["visit_id"] in ids][:1600]
    versions=defaultdict(lambda:{"visits":0,"app_interest_click":0,"checkout_click":0,"scroll_25":0,"scroll_50":0,"scroll_75":0,"scroll_90":0,"scroll_100":0})
    for v in good:
        a=versions[v["landing_version"] or "unknown"]
        a["visits"]+=1
        for k in ("app_interest_click","checkout_click","scroll_25","scroll_50","scroll_75","scroll_90","scroll_100"): a[k]+=v[k]
    accepted={v["visit_id"] for v in good}
    groups=defaultdict(set)
    counts=Counter()
    for e in events:
        if e["visit_id"] in accepted and e["event"] in ("section_view","checkout_click","app_interest_click","theme_view"):
            key=(e["event"],e.get("slot",""),e.get("landing_version",""))
            groups[key].add(e["visit_id"]); counts[key]+=1
    breakdown=[{"event":k[0],"slot":k[1],"landing_version":k[2],"visits":len(ids),"events":counts[k]} for k,ids in groups.items()]
    return {
      "by_version":[{"landing_version":k,**v} for k,v in versions.items()],
      "event_breakdown":breakdown,
      "campaign":campaign,"since":dt.isoformat(),"window_days":days,"generated_at":result["at"],
      "scope":"exact_campaign","complete_aggregates":True,"detail_complete":len(good)<=120,
      "summary":summary,"by_source":src,"by_day":[{"day":k,**daily[k]} for k in sorted(daily,reverse=True)],
      "recent_visits":latest,"visit_events":detailed,"hotmart_analytics_events":result["hotmart"],
      "note":"Indicadores agregados exatos para a chave de campanha + data inicial. Máximo 14 dias pela retenção. Detalhes limitados a 120 visitas e 1600 eventos; eventos Hotmart somente com xcod exclusivo dos anúncios da campanha selecionada."
    }

if __name__=="__main__":
    import sys
    r=query_campaign(sys.argv[1],sys.argv[2],int(sys.argv[3]))
    print(json.dumps(r,ensure_ascii=False,indent=2))
