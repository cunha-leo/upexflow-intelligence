"""Creative Intelligence: campaign-scoped, read-only official Meta previews.
Never return raw iframe HTML or access tokens. Temporary preview URLs are private.
"""
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit,parse_qs
from urllib.request import Request,build_opener,HTTPRedirectHandler,urlopen
from concurrent.futures import ThreadPoolExecutor
import threading,time
from meta_insights import CAMPAIGNS,report,BRT
from campaign_lab import _token,_optional

FORMATS={"INSTAGRAM_REELS":"Instagram Reels","INSTAGRAM_STORY":"Instagram Stories","INSTAGRAM_STANDARD":"Instagram Feed","MOBILE_FEED_STANDARD":"Facebook Feed mobile","FACEBOOK_REELS_MOBILE":"Facebook Reels"}
CACHE={}
LOCK=threading.Lock()
MAX_IMAGE=2_000_000

def _url(value,preview=False):
    if not isinstance(value,str) or len(value)>12000:return None
    try:
        u=urlsplit(value)
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443) or u.fragment:return None
        if any(k.lower() in ("access_token","appsecret_proof","client_secret") for k in parse_qs(u.query)):return None
        if preview:
            if u.hostname not in ("www.facebook.com","business.facebook.com") or u.path!="/ads/api/preview_iframe.php":return None
        elif not (u.hostname.endswith(".fbcdn.net") or u.hostname.endswith(".fbsbx.com")):return None
        return value
    except ValueError:return None

class PreviewParser(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        if tag=="iframe":
            value=_url(dict(attrs).get("src"),True)
            if value:self.urls.append(value)

def preview_url(doc):
    if not isinstance(doc,dict):return None
    for row in doc.get("data") or []:
        if not isinstance(row,dict) or not isinstance(row.get("body"),str):continue
        p=PreviewParser()
        try:p.feed(row["body"][:50000])
        except Exception:continue
        if p.urls:return p.urls[0]
    return None

def _text(v):
    return v[:1800] if isinstance(v,str) else None

def _creative(ad_id,name,doc):
    c=doc.get("creative") if isinstance(doc,dict) and str(doc.get("id"))==ad_id else None
    if not isinstance(c,dict):return {"ad_id":ad_id,"name":name,"state":"unavailable"},None
    story=c.get("object_story_spec") or {}
    if not isinstance(story,dict):story={}
    video=story.get("video_data") or {}
    link=story.get("link_data") or {}
    if not isinstance(video,dict):video={}
    if not isinstance(link,dict):link={}
    kind="video" if c.get("video_id") or video.get("video_id") else "image" if c.get("image_hash") or link.get("image_hash") else None
    thumb=_url(c.get("thumbnail_url"))
    out={"ad_id":ad_id,"name":name,"state":"ok","creative_id":_text(c.get("id")),
         "object_type":_text(c.get("object_type")),"format":kind,"thumbnail_available":bool(thumb),
         "copy":_text(c.get("body") or video.get("message") or link.get("message")),
         "title":_text(c.get("title") or video.get("title") or link.get("name")),
         "effective_status":_text(doc.get("effective_status"))}
    return out,thumb

def _ad(campaign,ad_id):
    if campaign not in CAMPAIGNS or ad_id not in CAMPAIGNS[campaign][1]:raise ValueError("invalid_ad")
    return CAMPAIGNS[campaign][1][ad_id]

def _read_ad(campaign,ad_id,token,fetch):
    name=_ad(campaign,ad_id)
    key=(campaign,ad_id)
    with LOCK:
        saved=CACHE.get(key)
        if saved and time.monotonic()-saved[0]<180:return saved[1],saved[2]
    doc=_optional(fetch,token,ad_id,{"fields":"id,effective_status,creative{id,thumbnail_url,object_type,video_id,title,body,object_story_spec}"})
    result,thumb=_creative(ad_id,name,doc)
    with LOCK:CACHE[key]=(time.monotonic(),result,thumb)
    return result,thumb

def library(campaign,fetch=urlopen):
    if campaign not in CAMPAIGNS:raise ValueError("invalid_campaign")
    try:token=_token()
    except (ValueError,OSError):return {"state":"authorization_required","product_key":"mapa","campaign":campaign,"rows":[]}
    ads=CAMPAIGNS[campaign][1]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(_read_ad,campaign,aid,token,fetch) for aid in ads]
        rows=[f.result()[0] for f in futures]
    metrics=report(campaign=campaign)
    valid=metrics.get("available") is True and metrics.get("campaign")==campaign
    by_id={r["ad_id"]:r for r in metrics.get("rows",[])} if valid else {}
    return {"state":"ok","product_key":"mapa","campaign":campaign,"observed_at":datetime.now(BRT).isoformat(),
        "metric_period":metrics.get("range_text") if valid else None,
        "rows":[{**r,"metrics":{k:by_id[r["ad_id"]].get(k) for k in ("impressions","link_clicks","reach","spend","ctr","cpc")} if r["ad_id"] in by_id else None} for r in rows]}

def preview(campaign,ad_id,placement,fetch=urlopen):
    _ad(campaign,ad_id)
    if placement not in FORMATS:raise ValueError("invalid_placement")
    try:token=_token()
    except (ValueError,OSError):return {"state":"authorization_required"}
    doc=_optional(fetch,token,ad_id+"/previews",{"ad_format":placement})
    u=preview_url(doc)
    return {"state":"ok","url":u,"placement":placement} if u else {"state":"unavailable"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def thumbnail(campaign,ad_id):
    _ad(campaign,ad_id)
    _,u=_read_ad(campaign,ad_id,_token(),urlopen)
    if not u:return None
    # Only trusted Meta CDN URL obtained directly from the authenticated API.
    # Never forward Authorization, cookies or user-controlled URLs.
    with build_opener(NoRedirect()).open(Request(u,headers={"Accept":"image/jpeg,image/png,image/webp"}),timeout=8) as r:
        typ=r.headers.get_content_type()
        data=r.read(MAX_IMAGE+1)
    if len(data)>MAX_IMAGE:return None
    if typ=="image/jpeg" and data.startswith(b"\xff\xd8\xff"):return data,typ
    if typ=="image/png" and data.startswith(b"\x89PNG\r\n\x1a\n"):return data,typ
    if typ=="image/webp" and data[:4]==b"RIFF" and data[8:12]==b"WEBP":return data,typ
    return None
