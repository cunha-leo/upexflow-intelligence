"""Export ONLY aggregates from the authorized legacy container (no visits/IDs).

Execute with python - inside the old Intelligence container. Writes safe JSON
to stdout for a separate import into the new isolated PostgreSQL service.
"""
from pathlib import Path
import json,re
ALLOWED_SUMMARY={
    "visits","page_view","quick_exit_observed","engaged_10","engaged_30",
    "scroll_start","scroll_5","scroll_10","scroll_25","scroll_50",
    "scroll_75","scroll_90","scroll_100","app_interest_click",
    "checkout_click","exit_seen","purchase_approved"
}
ALLOWED_RADAR={
    "visits","app_interest_visits","checkout_visits","after_exploration",
    "without_prior_signal","unclassified","app_before_checkout","section_before_checkout"
}

def numbers(doc, allowed):
    if not isinstance(doc,dict):
        return {}
    return {k:v for k,v in doc.items() if k in allowed and type(v) in (int,float)
            and 0<=v<1000000000000}

def export(folder):
    safe=[]
    for f in sorted(Path(folder).glob("scope-*.json")):
        try:
            wrapper=json.loads(f.read_text(encoding="utf-8-sig"))
            result=wrapper.get("result") or {}
            key=wrapper.get("key") or {}
            if (result.get("complete_aggregates") is not True or
                result.get("scope")!="exact_campaign" or
                result.get("campaign")!=key.get("campaign") or
                int(key.get("days",0)) not in (1,3,7,14)):
                continue
            campaign=str(result["campaign"])
            if not re.fullmatch(r"[a-z0-9_-]{3,90}",campaign):continue
            daily=[]
            for d in (result.get("by_day") or [])[:100]:
                if not isinstance(d,dict):continue
                entry=numbers(d,ALLOWED_SUMMARY)
                label=d.get("day") or d.get("date")
                if isinstance(label,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",label):
                    entry["day"]=label
                if entry:daily.append(entry)
            radar=(result.get("conversion_radar") or {})
            safe.append({
                "campaign_key":campaign,
                "window_since":str(key["since"]),
                "window_days":int(key["days"]),
                "generated_at":result.get("generated_at"),
                "saved_at":wrapper.get("saved_at"),
                "summary":numbers(result.get("summary"),ALLOWED_SUMMARY),
                "by_day":daily,
                "radar":numbers(radar.get("counts"),ALLOWED_RADAR)
            })
        except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError):
            continue
    return safe

if __name__=="__main__":
    print(json.dumps(export("/app/data/last-good-v32"),ensure_ascii=True,separators=(",",":")))
