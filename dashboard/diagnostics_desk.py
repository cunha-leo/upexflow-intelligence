"""HUB07: delivery to the *native* DeskcommCRM v1.147 webhook.

Never touches Desk source code or writes directly to Desk's database.
This worker is inert until the Desk manager creates an authenticated webhook
source through the official Desk API/MCP and mounts its URL + signing secret.
"""
import json
import re
import uuid
from hashlib import sha256
from hmac import new as hmac_new
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from psycopg2.extras import Json, RealDictCursor


def load_config(secret_reader):
    try:
        address=secret_reader("DIAGNOSTICS_DESK_WEBHOOK_URL_FILE")
        signature_key=secret_reader("DIAGNOSTICS_DESK_HMAC_SECRET_FILE")
    except (RuntimeError, OSError, ValueError):
        return None
    parsed=urlsplit(address)
    # An authenticated call over HTTPS, never raw HTTP or cross-domain redirect.
    if (parsed.scheme!="https" or parsed.hostname!="desk.upexflow.com"
        or not re.fullmatch(r"/api/v1/webhooks/in/[A-Za-z0-9_-]{15,200}",parsed.path)
        or parsed.query or parsed.fragment or parsed.username or parsed.password):
        return None
    if not isinstance(signature_key,str) or not 16<=len(signature_key)<=200:
        return None
    return address,signature_key


def payload_for_desk(row, email_state="not_queued"):
    """Flat fields accepted by Desk's public inbound mapper.

    external_id is the same immutable UUID from the UpexFlow quiz; repeated
    deliveries must not create duplicate lead cards.
    """
    answers=row.get("answers") or {}
    diagnosis=row.get("analysis") or {}
    attribution=row.get("attribution") or {}
    uid=str(row["id"])
    front=str(row["front"])
    result={
        "external_id":uid,
        "name":str(row["contact_name"])[:80],
        "email":str(row["contact_email"])[:254],
        "upex_frente":front,
        "upex_origem_pagina":str(row.get("origin_page") or "")[:240],
        "upex_id_diagnostico":"DX-"+uid[:8].upper(),
        "upex_status_pdf":"enviado_ao_servidor" if email_state=="accepted" else "pendente_envio",
        "upex_resumo":str(diagnosis.get("resumo",""))[:900],
        "upex_proximo_passo":str(diagnosis.get("proximo_passo",""))[:500],
        "upex_fonte":"UpexFlow Intelligence",
    }
    phone=row.get("contact_phone")
    if isinstance(phone,str) and phone.strip():result["phone"]=phone[:30]
    for key in ("utm_source","utm_medium","utm_campaign","utm_content","utm_term",
                "fbclid","fbc","fbp","gclid","ad_id","adset_id","campaign_id"):
        value=attribution.get(key)
        if isinstance(value,(str,int,float)) and str(value).strip():
            result[key]=str(value)[:180]
    if isinstance(answers,dict):
        for key,value in list(answers.items())[:24]:
            if key in {"email","name","phone","contact_name","contact_email",
                       "external_id","consent","ai_processing_authorized","marketing_consent"}:
                continue
            if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,45}",key):continue
            if isinstance(value,str) and value.strip():
                result["upex_resposta_"+key[:33]]=value[:850]
    opportunities=diagnosis.get("oportunidades") or []
    if isinstance(opportunities,list):
        result["upex_oportunidades"]="; ".join(str(x)[:180] for x in opportunities[:4])[:800]
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        return None


def desk_dispatch(db_connect, secret_reader, requester=None):
    """Deliver at most one due record, return status; no config = no write."""
    conf=load_config(secret_reader)
    if conf is None:return "unconfigured"
    url,key=conf
    from diagnostics_runtime import _record_event
    conn=db_connect()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT o.id AS outbox_id,o.submission_id::text AS submission_id,
              s.id::text AS id,s.front,s.origin_page,s.contact_name,
              s.contact_email,s.contact_phone,s.answers,s.analysis,s.attribution,
              COALESCE(email.state,'not_queued') AS email_state
             FROM upex_diagnostics.outbox o
             JOIN upex_diagnostics.submissions s ON s.id=o.submission_id
             LEFT JOIN upex_diagnostics.outbox email
               ON email.submission_id=s.id AND email.destination='email'
             WHERE o.destination='desk' AND o.attempts<5
               AND s.status='pdf_ready' AND s.retention_until>NOW()
               AND ((o.state IN ('pending','failed') AND o.next_attempt_at<=NOW())
                 OR (o.state='processing' AND o.last_attempt_at<NOW()-interval '25 minutes'))
             ORDER BY o.id LIMIT 1 FOR UPDATE OF o SKIP LOCKED""")
            row=cur.fetchone()
            if row is None:
                conn.rollback()
                return "empty"
            cur.execute("""UPDATE upex_diagnostics.outbox SET state='processing',
              attempts=attempts+1,last_attempt_at=NOW(),updated_at=NOW(),
              next_attempt_at=NOW()+interval '25 minutes' WHERE id=%s""",
              (row["outbox_id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    identifier=row["submission_id"]
    data=payload_for_desk(row,row["email_state"])
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf8')
    signature=hmac_new(key.encode('utf8'),raw,'sha256').hexdigest()
    req=Request(url,raw,{
        "Content-Type":"application/json",
        "X-Deskcomm-Signature":signature,
        "User-Agent":"UpexFlow-Intelligence-HUB07/1.0"
    },method="POST")
    requester=requester or build_opener(NoRedirect()).open
    accepted=False
    lead_id=None
    error_code="desk_unavailable"
    try:
        with requester(req,timeout=12) as response:
            if response.status not in (200,201,202):
                raise RuntimeError("unexpected_desk_status")
            result=json.loads(response.read(16_384).decode('utf8'))
            entry=result.get("data") if isinstance(result,dict) else None
            if not isinstance(entry,dict) or not isinstance(entry.get("lead_id"),str):
                raise RuntimeError("desk_receipt_missing")
            lead_id=entry["lead_id"]
            if not re.fullmatch("[0-9a-fA-F-]{36}",lead_id):
                raise RuntimeError("desk_lead_id_invalid")
            accepted=True
    except HTTPError as exc:
        error_code="desk_http_"+str(exc.code)
    except (URLError,TimeoutError,OSError,ValueError,RuntimeError):
        error_code="desk_delivery_failed"
    conn=db_connect()
    try:
        with conn.cursor() as cur:
            if accepted:
                cur.execute("""UPDATE upex_diagnostics.outbox SET state='accepted',
                  provider_message_id=%s,last_error_code=NULL,updated_at=NOW()
                  WHERE id=%s AND state='processing'""",(lead_id,row["outbox_id"]))
                _record_event(cur,identifier,"desk_accepted","desk",{"lead_id":lead_id})
            else:
                cur.execute("""UPDATE upex_diagnostics.outbox SET state='failed',
                  last_error_code=%s,updated_at=NOW(),
                  next_attempt_at=NOW()+interval '25 minutes'
                  WHERE id=%s AND state='processing'""",(error_code,row["outbox_id"]))
                _record_event(cur,identifier,"desk_failed","desk",{"code":error_code})
        conn.commit()
    finally:
        conn.close()
    return "accepted" if accepted else "failed"
