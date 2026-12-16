"""Read-only, deterministic data-quality miner over historical aggregates.

No speculative purchase attribution, no customer identity, no live monitoring
claims. Only evidence-backed warnings with campaign and source provenance.
"""
from datetime import datetime,timezone
from urllib.parse import parse_qs


def derive(rows,now=None):
    now=now or datetime.now(timezone.utc)
    signals=[]
    for row in rows:
        campaign=str(row.get("campaign_key") or "")[:100]
        if not campaign:continue
        saved=row.get("saved_at")
        if isinstance(saved,datetime):
            if saved.tzinfo is None:saved=saved.replace(tzinfo=timezone.utc)
            age=max(0,(now-saved).total_seconds())/3600
            if age>48:
                signals.append({"campaign":campaign,"type":"stale_snapshot",
                                "severity":"warning","age_hours":round(age,1),
                                "detail":"Snapshot histórico sem atualização recente."})
        summary=row.get("summary") or {}
        if not isinstance(summary,dict):continue
        visits=summary.get("visits")
        checkout=summary.get("checkout_click")
        if type(visits) is int and type(checkout) is int and visits==0 and checkout>0:
            signals.append({"campaign":campaign,"type":"inconsistent_funnel",
                            "severity":"warning",
                            "detail":"Cliques de checkout observados sem visitas agregadas."})
        elif type(visits) is int and visits==0:
            signals.append({"campaign":campaign,"type":"no_traffic_observed",
                            "severity":"info",
                            "detail":"Nenhuma visita registrada neste recorte histórico."})
    return {"source":"sanitized_historical_snapshots","live":False,
            "signals":signals[:50],"count":min(50,len(signals)),
            "policy":"Sinais objetivos; não são previsões nem diagnósticos comerciais."}


def get(path,query,db):
    if path!="/api/mining/signals":
        return None
    try:
        days=int(parse_qs(query).get("days",["3"])[0])
        if days not in (1,3,7,14):raise ValueError
    except (TypeError,ValueError):
        return 400,{"error":"invalid_days"}
    rows=db("""SELECT campaign_key,saved_at,summary
             FROM marketing.legacy_scope_snapshots
             WHERE window_days=%s
             ORDER BY saved_at DESC NULLS LAST LIMIT 100""",(days,))
    return 200,derive(rows)
