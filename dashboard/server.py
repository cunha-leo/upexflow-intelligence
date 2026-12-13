"""UpexFlow Intelligence — read-only dashboard backend.
Production mode is served behind Traefik + Authelia. Browser code never receives API or database credentials.
"""
from campaign_scope import query_campaign
from meta_insights import report as meta_live_report
from campaign_lab import compare as campaign_lab_compare, breakdown as campaign_lab_breakdown, start_collector
from creative_library import library as creative_library, preview as creative_preview, thumbnail as creative_thumbnail
from experiment_journal import read as journal_read, append as journal_append
from product_context import context as product_context
from ai_providers import status as ai_status, catalog as ai_catalog, save_key as ai_save_key, ask as ai_ask
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from urllib.request import Request, urlopen
import json
import hashlib
import os
import re
import threading
import time
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)
# Last-verified campaign snapshots live in the mounted runtime volume, never in Git.
SNAPSHOT_DIR = DATA / "last-good-v32"
SNAPSHOT_DIR.mkdir(exist_ok=True)
def snapshot_file(kind, key):
    digest = hashlib.sha256(json.dumps([kind, key], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return SNAPSHOT_DIR / (kind + "-" + digest + ".json")
def snapshot_save(kind, key, result):
    if not isinstance(result, dict):
        return
    path = snapshot_file(kind, key)
    document = {"kind":kind, "key":key, "saved_at":datetime.now(timezone.utc).isoformat(), "result":result}
    raw = json.dumps(document, ensure_ascii=False, separators=(",",":"))
    if len(raw.encode("utf-8")) > 9000000:
        return
    tmp = path.with_name(path.name + "." + str(os.getpid()) + "." + str(threading.get_ident()) + ".tmp")
    try:
        tmp.write_text(raw,encoding="utf-8")
        os.replace(tmp,path)
    except OSError as exc:
        print("[SNAPSHOT] save unavailable:", type(exc).__name__,flush=True)
        tmp.unlink(missing_ok=True)
def snapshot_load(kind,key):
    path = snapshot_file(kind,key)
    try:
        document=json.loads(path.read_text(encoding="utf-8"))
        if document.get("kind")!=kind or document.get("key")!=key:
            return None
        item=document.get("result")
        return item if isinstance(item,dict) else None
    except (OSError, ValueError, TypeError):
        return None
PORT = int(os.environ.get("MAPA_DASHBOARD_PORT", "18765"))
BIND_HOST = os.environ.get("MAPA_DASHBOARD_HOST", "127.0.0.1")
ALLOWED_HOSTS = {value.strip().lower() for value in os.environ.get("MAPA_ALLOWED_HOSTS", "127.0.0.1,localhost,intelligence.upexflow.com").split(",") if value.strip()}
ALLOWED_ORIGINS = {value.strip().lower() for value in os.environ.get("MAPA_ALLOWED_ORIGINS", "http://127.0.0.1:18765,http://localhost:18765,https://intelligence.upexflow.com").split(",") if value.strip()}
WINDOWS_EXPORT = Path(r"C:\Temp\MAPA-META-ANUNCIOS-2026-12-01.xlsx")
SOURCE_EXPORT = DATA / "meta-ads-latest.xlsx"
CAMPAIGN_EXPORT = DATA / "meta-campaigns-2026-12-02-0030.xlsx"
CAMPAIGN_LATEST = DATA / "meta-campaigns-latest.xlsx"
ALLOWED_DAYS = {"1", "3", "7", "14"}
CACHE = {}
LOCK = threading.Lock()
# One read-only campaign query in flight at a time to avoid multiplying DB load.
SCOPE_RUN_LOCK = threading.Lock()
SCOPE_STATE_LOCK = threading.Lock()
SCOPE_RUN_BUSY = False
SCOPE_NEXT_RETRY = {}
SCOPE_FAILED = {}
# Cached public landing probe: never block the campaign's local API response.
LANDING_CACHE = {"result":None,"inflight":False,"next_check":0}
def cached_landing():
    now=time.monotonic()
    with LOCK:
        result=LANDING_CACHE["result"]
        should_check=not LANDING_CACHE["inflight"] and now>=LANDING_CACHE["next_check"]
        if should_check:
            LANDING_CACHE["inflight"]=True
            LANDING_CACHE["next_check"]=now+90
    if should_check:
        def worker():
            try: health=check_landing()
            except Exception: health={"ok":False,"check_state":"error"}
            with LOCK:
                LANDING_CACHE["result"]=health
                LANDING_CACHE["inflight"]=False
        threading.Thread(target=worker,daemon=True,name="mapa-landing-health").start()
    return result or {"ok":False,"check_state":"pending"}
def cached_meta():
    try: return read_meta()
    except Exception as exc:
        print("[META-LOCAL] file report temporarily unavailable:",type(exc).__name__,flush=True)
        return {"available":False,"rows":[],"warning":"Arquivo Meta local temporariamente indisponivel"}
def schedule_scope_refresh(key,campaign,since,days):
    global SCOPE_RUN_BUSY
    scope_id=hashlib.sha256(json.dumps(key,sort_keys=True).encode("utf-8")).hexdigest()
    with SCOPE_STATE_LOCK:
        now=time.monotonic()
        if SCOPE_RUN_BUSY or now<SCOPE_NEXT_RETRY.get(scope_id,0):
            return
        SCOPE_RUN_BUSY=True
        # Limit retries on outages; remote access problems must not fan out.
        SCOPE_NEXT_RETRY[scope_id]=now+35
    def worker():
        global SCOPE_RUN_BUSY
        try:
            result=query_campaign(campaign,since,days)
            if (result.get("scope")!="exact_campaign" or result.get("campaign")!=campaign
                    or result.get("complete_aggregates") is not True):
                raise RuntimeError("Incomplete campaign scope")
            snapshot_save("scope",key,result)
            with SCOPE_STATE_LOCK:
                SCOPE_FAILED[scope_id]=False
                SCOPE_NEXT_RETRY[scope_id]=time.monotonic()+35
        except Exception as exc:
            print("[CAMPAIGN-SCOPE] read-only PostgreSQL query failed:",type(exc).__name__,flush=True)
            with SCOPE_STATE_LOCK:
                SCOPE_FAILED[scope_id]=True
                SCOPE_NEXT_RETRY[scope_id]=time.monotonic()+50
        finally:
            with SCOPE_STATE_LOCK:
                SCOPE_RUN_BUSY=False
    threading.Thread(target=worker,daemon=True,name="mapa-scope-read").start()


def excel_rows(path):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(si.itertext()))
        sheet = "xl/worksheets/sheet1.xml"
        if sheet not in z.namelist():
            return []
        root = ET.fromstring(z.read(sheet))
        rows = []
        for row in root.findall(".//m:sheetData/m:row", ns):
            d = {}
            for cell in row.findall("m:c", ns):
                loc = re.match(r"[A-Z]+", cell.get("r", ""))
                if not loc: continue
                idx = 0
                for ch in loc.group(): idx = idx * 26 + ord(ch) - 64
                val = cell.find("m:v", ns)
                inline = cell.find("m:is", ns)
                value = val.text if val is not None else "".join(inline.itertext()) if inline is not None else ""
                if cell.get("t") == "s" and value:
                    value = shared[int(value)]
                d[idx - 1] = value or ""
            if d:
                rows.append([d.get(i, "") for i in range(max(d) + 1)])
        return rows

def number(v):
    try:
        return float(str(v).replace(",", ".")) if v not in ("", "–", None) else 0.0
    except (TypeError, ValueError):
        return 0.0

def choose_meta_export():
    """Use uploaded snapshot or a newer, schema-validated local export in Downloads.
    This is NOT a connection to Meta; it never initiates downloads or API calls.
    """
    baseline = SOURCE_EXPORT if SOURCE_EXPORT.is_file() else WINDOWS_EXPORT
    best = baseline if baseline.is_file() else None
    newest = best.stat().st_mtime if best else 0
    if CAMPAIGN_EXPORT.is_file() and CAMPAIGN_EXPORT.stat().st_mtime > newest:
        best, newest = CAMPAIGN_EXPORT, CAMPAIGN_EXPORT.stat().st_mtime
    if CAMPAIGN_LATEST.is_file() and CAMPAIGN_LATEST.stat().st_mtime > newest:
        best, newest = CAMPAIGN_LATEST, CAMPAIGN_LATEST.stat().st_mtime
    downloads = Path.home() / "Downloads"
    if downloads.is_dir():
        recent = sorted(downloads.glob("*.xlsx"),
                        key=lambda f: f.stat().st_mtime if f.is_file() else 0,
                        reverse=True)[:30]
        shared = {"Impressões", "Cliques no link", "Valor gasto (BRL)"}
        required_ads = shared | {"Nome do anúncio", "Veiculação de anúncio"}
        required_campaigns = shared | {"Nome da campanha", "Veiculação da campanha"}
        for candidate in recent:
            try:
                stat = candidate.stat()
                if stat.st_mtime <= newest or stat.st_size > 8*1024*1024 or stat.st_size < 500:
                    continue
                if time.time() - stat.st_mtime < 5:
                    continue  # avoid partially completed browser download
                header_rows = excel_rows(candidate)
                if header_rows and (required_ads.issubset(set(map(str, header_rows[0])))
                                    or required_campaigns.issubset(set(map(str, header_rows[0])))):
                    best, newest = candidate, stat.st_mtime
                    break
            except (OSError, ValueError, KeyError, IndexError, ET.ParseError, zipfile.BadZipFile):
                continue
    return best

def read_meta():
    path = choose_meta_export()
    if path is None or not path.is_file():
        return {"available": False, "rows": [], "warning": "Nenhuma exportacao Meta importada"}
    try:
        sheet = excel_rows(path)
        if len(sheet) < 2:
            raise ValueError("Planilha sem anuncios")
        columns = sheet[0]
        by_name = {str(v).lower().strip(): i for i, v in enumerate(columns)}
        granularity = "campaigns" if "nome da campanha" in by_name and "nome do anúncio" not in by_name else "ads"
        def col(row, key):
            index = by_name.get(key.lower(), -1)
            return row[index] if 0 <= index < len(row) else ""
        names = []
        for row in sheet[1:]:
            name = str(col(row, "Nome da campanha" if granularity == "campaigns" else "Nome do anúncio"))
            if not name.strip(): continue
            status = str(col(row, "Veiculação da campanha" if granularity == "campaigns" else "Veiculação de anúncio"))
            impressions = int(number(col(row, "Impressões")))
            clicks = int(number(col(row, "Cliques no link")))
            spend = number(col(row, "Valor gasto (BRL)"))
            parts = [v.strip() for v in name.split("|")]
            short = parts[0] if parts else name
            group = ("Alcance" if "alcance" in name.lower() else
                     "Vendas C08/C09" if short in ("C08", "C09") or "C08+C09" in name else
                     "Vendas C10/C10-B" if short.startswith("C10") or "C10+C10-B" in name else
                     "Vendas históricas" if "vendas" in name.lower() else
                     "Outro")
            names.append({
                "name": name, "code": short, "group": group, "status": status,
                "impressions": impressions, "link_clicks": clicks,
                "spend": round(spend, 2),
                "ctr": round(100*clicks/impressions, 2) if impressions else 0,
                "cpc": round(spend/clicks, 2) if clicks else None
            })
        active = [x for x in names if x["status"] == "active"]
        measured = [x for x in names if x["impressions"] > 0 or x["link_clicks"] > 0 or x["spend"] > 0]
        start_col = by_name.get("início dos relatórios", -1)
        end_col = by_name.get("encerramento dos relatórios", -1)
        report_starts = [str(row[start_col]) for row in sheet[1:]
                         if 0 <= start_col < len(row) and str(row[start_col]).strip()]
        report_ends = [str(row[end_col]) for row in sheet[1:]
                       if 0 <= end_col < len(row) and str(row[end_col]).strip()]
        report_start = min(report_starts) if report_starts else None
        report_end = max(report_ends) if report_ends else None
        if report_start and report_end:
            range_text = report_start if report_start == report_end else report_start + " a " + report_end
        else:
            range_text = "período não informado"
        return {
            "available": True, "rows": measured,
            "granularity": granularity,
            "active_count": len(active),
            "imported_rows": len(names),
            "source_file": path.name,
            "source_mode": ("download_detected" if path.parent == Path.home() / "Downloads" else
                            "campaign_local_archive" if path == CAMPAIGN_EXPORT else "imported_local"),
            "source_modified_at": datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
            "range_text": range_text,
            "report_start": report_start,
            "report_end": report_end,
            "meta_automated": False,
            "summary": {
                "impressions": sum(x["impressions"] for x in names),
                "link_clicks": sum(x["link_clicks"] for x in names),
                "spend": round(sum(x["spend"] for x in names),2),
            },
            "warning": "Snapshot da Meta: NAO e tempo real e NAO tem a mesma janela do Analytics. Nao calcular taxas cruzando esses periodos."
        }
    except (ValueError, IndexError, KeyError, ET.ParseError, zipfile.BadZipFile) as e:
        return {"available": False, "rows": [], "warning": "Exportacao Meta invalida: "+str(e)[:100]}

def check_landing():
    try:
        with urlopen(Request("https://upexflow.com/mapa/",headers={"User-Agent":"MAPA-Health/1.0"}),timeout=7) as res:
            body = res.read(800000).decode("utf-8","replace")
            return {"ok":res.status == 200,
                    "http_status":res.status,
                    "tracker_in_html": "mapa-analytics.js" in body}
    except Exception:
        return {"ok":False,"http_status":None,"tracker_in_html":False}

def overview(days,campaign_only=False):
    key = str(days) + (":campaign" if campaign_only else ":history")
    with LOCK:
        if key in CACHE and time.monotonic() - CACHE[key][0] < 28:
            return CACHE[key][1]
    errors = []
    if campaign_only:
        # Exact campaign scope is queried separately through the read-only PostgreSQL connection.
        analytics={"by_source":[],"summary":{},"recent_visits":[],"visit_events":[]}
        hotmart={"scope":"not_requested_for_campaign"}
        notes="Métricas exatas por campanha usam /api/campaign-scope."
    else:
        # Do not fall back to SSH, old local snapshots, or unscoped data on the hosted service.
        analytics={"summary":{},"by_source":[],"recent_visits":[],"visit_events":[],"by_day":[],"hotmart_analytics_events":[]}
        hotmart={}
        errors.append("O histórico geral está temporariamente indisponível neste ambiente. Selecione T02, T03, T04 ou uma das T05 para consultar dados isolados.")
        notes="Histórico geral desabilitado no primeiro deploy; consultas T02/T03/T04/T05 BR/T05 LATAM permanecem isoladas."
    payload={
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "analytics":analytics,
        "hotmart":hotmart,
        "landing":cached_landing(),
        "meta":cached_meta(),
        "errors":errors,
        "limits":{
            "same_window":False,
            "hotmart_external_verified":False,
            "meta_automated":True,
            "notes":notes
        },
    }
    with LOCK:
        CACHE[key]=(time.monotonic(),payload)
    return payload

def request_host_allowed(handler):
    host = handler.headers.get("Host", "").split(":", 1)[0].strip().lower().rstrip(".")
    return host in ALLOWED_HOSTS


def request_origin_allowed(handler):
    origin = handler.headers.get("Origin", "").strip().lower().rstrip("/")
    return origin in ALLOWED_ORIGINS


class Server(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[%s] %s" % (datetime.now().strftime("%H:%M:%S"),fmt%args),flush=True)

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not request_host_allowed(self):
            return self.reply(403,b'Forbidden','text/plain')
        url=urlsplit(self.path)
        if url.path == "/healthz":
            return self.reply(200,b'{"status":"ok"}',"application/json")
        if url.path == "/readyz":
            try:
                from campaign_scope import _db_connect
                conn = _db_connect()
                conn.close()
                return self.reply(200,b'{"status":"ready"}',"application/json")
            except Exception:
                return self.reply(503,b'{"status":"not_ready"}',"application/json")
        if url.path == "/api/catalog":
            from campaign_catalog import PRODUCTS, discover
            q=parse_qs(url.query)
            portfolio=q.get("portfolio",[""])[0]
            product=next((p for p in PRODUCTS if p["portfolio_id"]==portfolio),None)
            if not product:return self.reply(400,b'{"error":"invalid_portfolio"}',"application/json")
            result=discover(product,DATA/"campaign-catalog")
            return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
        if url.path == "/api/catalog-scope":
            from catalog_scope import report
            q=parse_qs(url.query)
            try:
                keys=tuple(q.get(k,[""])[0] for k in ("portfolio","account","product","campaign"))
                days=int(q.get("days",["3"])[0])
                result=report(*keys,days,DATA/"campaign-catalog")
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"error":"invalid_or_unassigned_scope"}',"application/json")
            except Exception:
                return self.reply(503,b'{"error":"scope_unavailable"}',"application/json")
        if url.path == "/api/trade-scope":
            from trade_scope import query, arrival_report
            from portfolio_scope import resolve, LEONARDO
            from meta_insights import trade_report
            q = parse_qs(url.query)
            try:
                keys = tuple(q.get(k, [""])[0] for k in ("portfolio","account","product","campaign"))
                scope = resolve(*keys)
                if scope.portfolio_id != LEONARDO:
                    raise ValueError("wrong portfolio")
                since = q.get("since", ["2026-12-08T00:00:00-03:00"])[0]
                days = int(q.get("days", ["3"])[0])
                from datetime import datetime as dt_parse
                if days not in (1,3,7,14) or dt_parse.fromisoformat(since).tzinfo is None:
                    raise ValueError("invalid window")
            except (ValueError, TypeError):
                return self.reply(400,b'{"error":"invalid_scope"}',"application/json")
            result = {"portfolio_id":scope.portfolio_id,"campaign":scope.campaign_key,"meta":None,"analytics":None,"arrivals":None,"errors":[]}
            try:
                result["meta"] = trade_report()
            except Exception:
                result["errors"].append("Meta indisponivel")
            try:
                result["analytics"] = query(*keys,since,days)
            except Exception:
                result["errors"].append("Analytics indisponivel")
            try:
                result["arrivals"] = arrival_report(*keys,since,days)
            except Exception:
                result["errors"].append("Contagem do servidor indisponivel")
            return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
        if url.path == "/api/diagnostics-summary":
            try:
                from diagnostics_dashboard import query_summary
                q=parse_qs(url.query)
                days=int(q.get("days",["30"])[0])
                result=query_summary(days)
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"state":"invalid_window"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable","reason":"diagnostics_source_unavailable"}',"application/json")
        if url.path == "/api/campaign-scope":
            q=parse_qs(url.query)
            campaign=q.get("campaign",[""])[0]
            since=q.get("since",[""])[0]
            try:
                days=int(q.get("days",["3"])[0])
                # Key MUST include the campaign, since and days: T01 and T02 never share snapshots.
                from campaign_scope import VALID, _parse
                if not VALID.fullmatch(campaign) or days not in (1,3,7,14):
                    raise ValueError("Invalid scope")
                parsed=_parse(since)
                if parsed.tzinfo is None:
                    raise ValueError("Timezone required")
                canonical_since=parsed.isoformat()
                key={"campaign":campaign,"since":canonical_since,"days":days}
                # Schedule one SSH attempt; return immediately from a verified
                # snapshot, never wait 24 seconds per browser request.
                schedule_scope_refresh(key,campaign,canonical_since,days)
                previous=snapshot_load("scope",key)
                if not previous or previous.get("scope")!="exact_campaign" or previous.get("campaign")!=campaign or previous.get("complete_aggregates") is not True:
                    return self.reply(503,b'{"error":"Consulta em atualizacao; nenhuma leitura valida para este filtro"}',"application/json")
                try:
                    file_age=max(0.0,time.time()-snapshot_file("scope",key).stat().st_mtime)
                except OSError:
                    file_age=999999.0
                result={**previous}
                with SCOPE_STATE_LOCK:
                    refreshing=SCOPE_RUN_BUSY
                result["_freshness"]={
                    "refreshing":refreshing,
                    "state":"recent" if file_age<=90 else "stale",
                    "as_of":previous.get("generated_at"),
                    "age_seconds":round(file_age,1),
                    "reason":"Recent verified snapshot" if file_age<=90 else "Awaiting new remote read"}
                body=json.dumps(result,ensure_ascii=False).encode("utf-8")
                return self.reply(200,body,"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"error":"Filtros de campanha invalidos"}',"application/json")
        if url.path in ("/api/campaign-lab","/api/campaign-lab-breakdown"):
            q=parse_qs(url.query)
            try:
                days=int(q.get("days",["1"])[0])
                if url.path=="/api/campaign-lab":
                    result=campaign_lab_compare(DATA,days)
                else:
                    result=campaign_lab_breakdown(q.get("campaign",[""])[0],days,q.get("dimension",[""])[0])
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"error":"Invalid campaign lab filters"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if url.path in ("/api/ai-status","/api/ai-models"):
            try:
                q=parse_qs(url.query)
                result=ai_status() if url.path=="/api/ai-status" else ai_catalog(q.get("provider",[""])[0],force=q.get("refresh",[""])[0]=="1")
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"state":"invalid_provider"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if url.path == "/api/product-context":
            try:
                q=parse_qs(url.query)
                def context_snapshot(key):
                    doc=snapshot_load("scope",key)
                    age=max(0.0,time.time()-snapshot_file("scope",key).stat().st_mtime) if doc else 999999.0
                    return doc,age
                result=product_context(DATA,q.get("product",[""])[0],q.get("campaign",[""])[0],q.get("since",[""])[0],int(q.get("days",["7"])[0]),lambda c:meta_live_report(campaign=c),context_snapshot)
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"state":"invalid_scope"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if url.path == "/api/experiment-journal":
            try:
                result=journal_read(DATA,parse_qs(url.query).get("campaign",[""])[0])
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"state":"invalid_filter_or_journal"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if url.path in ("/api/creative-library","/api/creative-preview","/api/creative-thumbnail"):
            q=parse_qs(url.query)
            try:
                campaign=q.get("campaign",[""])[0]
                ad_id=q.get("ad",[""])[0]
                if url.path=="/api/creative-thumbnail":
                    result=creative_thumbnail(campaign,ad_id)
                    return self.reply(200,result[0],result[1]) if result else self.reply(404,b"Unavailable","text/plain")
                result=creative_library(campaign) if url.path=="/api/creative-library" else creative_preview(campaign,ad_id,q.get("placement",[""])[0])
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError):
                return self.reply(400,b'{"state":"invalid_filter"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if url.path == "/api/meta-live":
            try:
                campaign=parse_qs(url.query).get("campaign",["mapa_criterio_v2_202612"])[0]
                report=meta_live_report(campaign=campaign)
                body=json.dumps(report,ensure_ascii=False).encode("utf-8")
                return self.reply(200,body,"application/json; charset=utf-8")
            except Exception:
                return self.reply(503,b'{"available":false,"reason":"service_failed"}',"application/json")
        if url.path == "/api/overview":
            days=parse_qs(url.query).get("days",["3"])[0]
            if days not in ALLOWED_DAYS: days="3"
            try:
                campaign_only=parse_qs(url.query).get("scope",[""])[0]=="campaign"
                result=overview(int(days),campaign_only=campaign_only)
                body=json.dumps(result,ensure_ascii=False).encode("utf-8")
                return self.reply(200,body,"application/json; charset=utf-8")
            except Exception:
                return self.reply(503,b'{"error":"Relatorio temporariamente indisponivel"}',"application/json")
        if url.path == "/favicon.ico":
            return self.reply(204,b"","image/x-icon")
        files={"/trade.html":"trade.html","/trade.js":"trade.js","/":"index.html","/app.js":"app.js","/style.css":"style.css","/campaign-lab.js":"campaign-lab.js","/workspace.js":"workspace.js","/creative-library.js":"creative-library.js","/experiment-journal.js":"experiment-journal.js","/ai-agent.js":"ai-agent.js","/diagnostics.js":"diagnostics.js"}
        f=files.get(url.path)
        if not f: return self.reply(404,b"Not found","text/plain")
        path=HERE / f
        if not path.is_file(): return self.reply(503,b"Missing local asset","text/plain")
        typ="text/html; charset=utf-8" if f.endswith(".html") else (
            "text/css; charset=utf-8" if f.endswith(".css") else "text/javascript; charset=utf-8")
        return self.reply(200,path.read_bytes(),typ)

    def do_POST(self):
        # Service-to-service signed bridge: Hub -> Intelligence. No browser
        # secrets. The SMTP callback is protected by a single-use token.
        if self.path in (
                "/api/diagnostics/intake","/api/diagnostics/status",
                "/api/diagnostics/pdf","/api/diagnostics/receipt",
                "/api/diagnostics/payload"):
            try:
                from diagnostics_runtime import authorized, submit, status as diag_status
                from diagnostics_runtime import pdf_bytes, acknowledge, delivery_payload
                if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":
                    return self.reply(415,b'{"error":"unsupported_content_type"}',"application/json")
                length=int(self.headers.get("Content-Length","0"))
                cap=32000 if self.path=="/api/diagnostics/intake" else 2500
                if not 1<=length<=cap:
                    return self.reply(413,b'{"error":"invalid_length"}',"application/json")
                raw=self.rfile.read(length)
                if self.path not in ("/api/diagnostics/receipt","/api/diagnostics/payload"):
                    if not authorized(raw,self.headers.get("x-upex-timestamp"),
                                      self.headers.get("x-upex-signature")):
                        return self.reply(403,b'{"error":"unauthorized"}',"application/json")
                doc=json.loads(raw)
                if not isinstance(doc,dict):raise ValueError("invalid_json")
                if self.path=="/api/diagnostics/intake":
                    result=submit(doc);code=202
                elif self.path=="/api/diagnostics/status":
                    result=diag_status(doc.get("id"),doc.get("access_token"));code=200
                elif self.path=="/api/diagnostics/pdf":
                    content=pdf_bytes(doc.get("id"),doc.get("access_token"))
                    return self.reply(200,content,"application/pdf")
                elif self.path=="/api/diagnostics/receipt":
                    result=acknowledge(doc);code=200
                else:
                    result=delivery_payload(doc);code=200
                return self.reply(code,json.dumps(result,ensure_ascii=False).encode("utf-8"),
                                  "application/json; charset=utf-8")
            except PermissionError:
                return self.reply(403,b'{"error":"forbidden"}',"application/json")
            except FileNotFoundError:
                return self.reply(409,b'{"error":"pdf_pending"}',"application/json")
            except (ValueError,TypeError,UnicodeError):
                return self.reply(422,b'{"error":"invalid_diagnostic"}',"application/json")
            except Exception as exc:
                print("[diagnostics] api unavailable",type(exc).__name__,flush=True)
                return self.reply(503,b'{"error":"diagnostics_unavailable"}',"application/json")
        if not request_host_allowed(self):
            return self.reply(403,b'Forbidden','text/plain')
        if not request_origin_allowed(self):
            return self.reply(403,b'Forbidden','text/plain')
        if self.path in ("/api/ai-credential","/api/ai-ask"):
            try:
                if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":
                    return self.reply(415,b'{"state":"invalid_content_type"}',"application/json")
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=(6000 if self.path=="/api/ai-credential" else 130000):
                    return self.reply(413,b'{"state":"invalid_length"}',"application/json")
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):raise ValueError("invalid_body")
                result=ai_save_key(data.get("provider"),data.get("key")) if self.path=="/api/ai-credential" else ai_ask(data)
                return self.reply(200,json.dumps(result,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError,UnicodeError):
                return self.reply(400,b'{"state":"invalid_request"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if self.path == "/api/experiment-journal":
            try:
                if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":
                    return self.reply(415,b'{"state":"invalid_content_type"}',"application/json")
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=16000:
                    return self.reply(413,b'{"state":"invalid_length"}',"application/json")
                body=json.loads(self.rfile.read(length))
                item=journal_append(DATA,body)
                return self.reply(201,json.dumps({"state":"saved","entry":item},ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
            except (ValueError,TypeError,UnicodeError):
                return self.reply(400,b'{"state":"invalid_entry"}',"application/json")
            except Exception:
                return self.reply(503,b'{"state":"unavailable"}',"application/json")
        if self.path != "/api/import-meta":
            return self.reply(404,b"Not found","text/plain")
        length=int(self.headers.get("Content-Length","0") or "0")
        if length < 500 or length > 8*1024*1024:
            return self.reply(413,b'{"error":"Arquivo fora do limite (8 MB)"}',"application/json")
        raw=self.rfile.read(length)
        temp=DATA/"meta-uploading.xlsx"
        try:
            temp.write_bytes(raw)
            if not zipfile.is_zipfile(temp): raise ValueError("Arquivo nao e XLSX")
            rows=excel_rows(temp)
            if not rows:
                raise ValueError("Exportacao vazia")
            headers = set(map(str, rows[0]))
            is_ads = {"Nome do anúncio","Veiculação de anúncio","Impressões","Valor gasto (BRL)","Cliques no link"}.issubset(headers)
            is_campaign = {"Nome da campanha","Veiculação da campanha","Impressões","Valor gasto (BRL)","Cliques no link"}.issubset(headers)
            if not (is_ads or is_campaign):
                raise ValueError("Exportacao incompativel")
            os.replace(temp,CAMPAIGN_LATEST if is_campaign else SOURCE_EXPORT)
            with LOCK:CACHE.clear()
            return self.reply(200,b'{"ok":true}',"application/json")
        except Exception:
            temp.unlink(missing_ok=True)
            return self.reply(400,b'{"error":"XLSX de anuncios invalido"}',"application/json")

if __name__ == "__main__":
    httpd=ThreadingHTTPServer((BIND_HOST,PORT),Server)
    print("UpexFlow Intelligence listening on %s:%d"%(BIND_HOST,PORT),flush=True)
    start_collector(DATA)
    from diagnostics_runtime import start_worker
    start_worker()
    httpd.serve_forever()
