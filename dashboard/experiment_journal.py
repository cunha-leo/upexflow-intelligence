"""Private append-only experiment journal. Product-scoped, explicit user entries.
No updates to Meta, landing or checkout. No external model calls.
"""
from datetime import datetime,timezone
from pathlib import Path
from contextlib import contextmanager
from uuid import uuid4
import json,os,threading
try:
    import fcntl
except ImportError:
    fcntl=None
from meta_insights import CAMPAIGNS
LOCK=threading.RLock()
MAX_BYTES=8_000_000
CATEGORIES={"campaign","targeting","budget","creative","landing","checkout","hypothesis","decision","correction"}
def _path(root):
    return Path(root)/"experiment-journal"/"mapa.jsonl"
@contextmanager
def _locked(path,mode):
    with LOCK:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open(mode,encoding="utf-8") as f:
            if fcntl:fcntl.flock(f.fileno(),fcntl.LOCK_EX)
            try:yield f
            finally:
                if fcntl:fcntl.flock(f.fileno(),fcntl.LOCK_UN)
def _read(f):
    f.seek(0)
    rows=[]
    for line in f:
        row=json.loads(line)
        if not isinstance(row,dict) or row.get("product_key")!="mapa":raise ValueError("journal_invalid")
        rows.append(row)
    return rows
def _text(obj,key,limit,required=False):
    v=obj.get(key,"")
    if not isinstance(v,str) or len(v)>limit:raise ValueError("invalid_"+key)
    v=v.strip()
    if required and not v:raise ValueError("required_"+key)
    return v
def _time(v):
    if not isinstance(v,str) or len(v)>40:raise ValueError("invalid_time")
    stamp=datetime.fromisoformat(v)
    if stamp.tzinfo is None:raise ValueError("timezone_required")
    return stamp.astimezone(timezone.utc).isoformat()
def validate(obj):
    if not isinstance(obj,dict) or obj.get("product_key")!="mapa":raise ValueError("invalid_product")
    campaign=obj.get("campaign","")
    if not isinstance(campaign,str) or (campaign and campaign not in CAMPAIGNS):raise ValueError("invalid_campaign")
    category=obj.get("category")
    if not isinstance(category,str) or category not in CATEGORIES:raise ValueError("invalid_category")
    item={"product_key":"mapa","campaign":campaign or None,"category":category,
          "occurred_at":_time(obj.get("occurred_at")),"title":_text(obj,"title",160,True),
          "before":_text(obj,"before",1200),"after":_text(obj,"after",1200,True),
          "hypothesis":_text(obj,"hypothesis",1200),"criterion":_text(obj,"criterion",800),
          "source":_text(obj,"source",300),"related_id":_text(obj,"related_id",40)}
    follow=obj.get("review_at","")
    item["review_at"]=_time(follow) if follow else None
    if item["review_at"] and item["review_at"]<item["occurred_at"]:raise ValueError("review_before_event")
    return item
def append(root,obj):
    item=validate(obj);p=_path(root)
    with _locked(p,"a+") as f:
        if os.fstat(f.fileno()).st_size>MAX_BYTES:raise ValueError("journal_limit")
        rows=_read(f)
        if item["related_id"] and not any(x["id"]==item["related_id"] for x in rows):raise ValueError("unknown_related_id")
        item.update(id=uuid4().hex,recorded_at=datetime.now(timezone.utc).isoformat(),entry_source="manual")
        raw=json.dumps(item,ensure_ascii=False,separators=(",",":"))+"\n"
        if os.fstat(f.fileno()).st_size+len(raw.encode("utf-8"))>MAX_BYTES:raise ValueError("journal_limit")
        f.write(raw);f.flush();os.fsync(f.fileno())
    return item
def read(root,campaign=""):
    if campaign and campaign not in CAMPAIGNS:raise ValueError("invalid_campaign")
    p=_path(root)
    if not p.exists():return {"state":"ok","product_key":"mapa","total":0,"rows":[]}
    with _locked(p,"a+") as f:
        if os.fstat(f.fileno()).st_size>MAX_BYTES:raise ValueError("journal_limit")
        rows=_read(f)
    if campaign:rows=[r for r in rows if r["campaign"] in (None,campaign)]
    rows.sort(key=lambda r:(r["occurred_at"],r["recorded_at"]),reverse=True)
    return {"state":"ok","product_key":"mapa","total":len(rows),"rows":rows[:200]}
