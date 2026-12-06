"""Internal product context contract. No AI provider calls or campaign writes."""
from datetime import datetime,timezone
from meta_insights import CAMPAIGNS
from campaign_lab import _read_history
from experiment_journal import read as journal_read

def pick(row,keys):
    return {k:row[k] for k in keys if isinstance(row,dict) and k in row}

RADAR_COUNTS=("visits","app_interest_visits","checkout_visits","after_exploration",
              "without_prior_signal","unclassified","app_before_checkout","section_before_checkout")
RADAR_VERSION_COUNTS=("visits","app_interest_visits","checkout_visits","after_exploration",
                      "without_prior_signal","unclassified")
def safe_radar(source):
    """Defensive, aggregate-only projection for LLM context; never pass raw visits."""
    if not isinstance(source,dict) or source.get("schema_version")!=1:return None
    def ints(row,fields):
        return {k:v for k in fields
                if isinstance(row,dict) and type(v:=row.get(k)) is int and v>=0}
    hotmart=source.get("hotmart",{})
    versions=source.get("by_version",[])
    return {"schema_version":1,"counts":ints(source.get("counts"),RADAR_COUNTS),
            "hotmart":{**ints(hotmart,("matched_notifications","approved_notifications")),
                       "approved_unique_purchases":None},
            "by_version":[{"landing_version":str(r.get("landing_version","unknown"))[:100],
                           **ints(r,RADAR_VERSION_COUNTS)}
                          for r in versions[:30] if isinstance(r,dict)] if isinstance(versions,list) else []}

def context(root,product,campaign,since,days,meta_read,snapshot_read):
    if product!="mapa" or campaign not in CAMPAIGNS or days not in (1,3,7,14):
        raise ValueError("invalid_scope")
    dt=datetime.fromisoformat(since)
    if dt.tzinfo is None:raise ValueError("timezone_required")
    canonical=dt.isoformat()
    result={"state":"ok","schema_version":1,"product_key":"mapa","selected_campaign":campaign,
            "generated_at":datetime.now(timezone.utc).isoformat(),
            "scope":{"campaign":campaign,"since":canonical,"days":days},
            "meta":None,"analytics":None,"campaign_history":[],"journal":None,
            "warnings":["Meta campaign lifetime and first-party analytics windows may differ.",
                        "Never infer causality or compare different objectives as equivalent.",
                        "Hotmart event counts are not deduplicated purchases.",
                        "No individual visit records, raw audience references, secrets or preview URLs included."]}
    try:
        m=meta_read(campaign)
        if m.get("available") is True and m.get("campaign")==campaign:
            result["meta"]={**pick(m,("campaign","source_mode","source_modified_at","range_text","report_start","report_end","summary","campaign_reach","daily_impressions")),
                            "rows":[pick(r,("ad_id","name","impressions","link_clicks","reach","spend","ctr","cpc","landing_page_views")) for r in m.get("rows",[])],
                            "state":"reported"}
    except Exception:pass
    try:
        a,age=snapshot_read({"campaign":campaign,"since":canonical,"days":days})
        if a and a.get("scope")=="exact_campaign" and a.get("campaign")==campaign and a.get("complete_aggregates") is True and a.get("since")==canonical and a.get("window_days")==days:
            result["analytics"]={**pick(a,("campaign","since","window_days","generated_at","summary","by_version","by_day")),
                                 "state":"recent" if age<=90 else "stale","age_seconds":round(age,1),
                                 "hotmart_events":[pick(r,("event_type","origin_code","events")) for r in a.get("hotmart_analytics_events",[])]}
            result["analytics"]["conversion_radar"]=safe_radar(a.get("conversion_radar"))
    except Exception:pass
    for key in CAMPAIGNS:
        try:
            h=_read_history(root,key)
            revs=h["configurations"]
            reports=h["reports"]
            result["campaign_history"].append({"campaign":key,"state":"observed" if revs or reports else "empty",
                    "configuration_revisions":len(revs),"latest_configuration":revs[-1] if revs else None,
                    "latest_reports":reports[-5:]})
        except Exception:
            result["campaign_history"].append({"campaign":key,"state":"unavailable"})
    try:
        j=journal_read(root)
        result["journal"]={"total":j["total"],"entries":j["rows"][:20],"state":"ok"}
    except Exception:pass
    return result
