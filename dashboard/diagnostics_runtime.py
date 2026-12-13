"""HUB07 diagnostic intake and worker inside the existing Intelligence service.

PostgreSQL registry and owner-managed private PDF files. No extra daemon,
database instance or CRM. Never log personal responses or secrets.
"""
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest, new as hmac_new
from pathlib import Path
import base64
import html
import json
import os
import re
import secrets
import threading
import time
import uuid
from urllib.request import Request, urlopen

import psycopg2
from psycopg2.extras import Json, RealDictCursor

from diagnostics_engine import analyze, build_pdf, diagnostic_cta

FRONTS = {"main","services","systems","automations","products","partners"}
LOCALES = {"pt-br","en","es"}
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
MAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
DATA = Path(os.environ.get("INTELLIGENCE_DATA_DIR", "/app/data")) / "diagnostics"


def _read_secret(env_key):
    filename = os.environ.get(env_key, "")
    if not filename:
        raise RuntimeError("diagnostics secret not configured")
    file = Path(filename)
    if not file.is_file() or file.stat().st_size > 4096:
        raise RuntimeError("diagnostics secret not available")
    return file.read_text(encoding="utf-8").strip()


def _db():
    return psycopg2.connect(
        host=os.environ.get("DIAGNOSTICS_DB_HOST", "projects-upexflow-products-db"),
        port=int(os.environ.get("DIAGNOSTICS_DB_PORT", "5432")),
        dbname=os.environ.get("DIAGNOSTICS_DB_NAME", "postgres"),
        user="upex_diagnostics_writer",
        password=_read_secret("DIAGNOSTICS_DB_WRITE_PASSWORD_FILE"),
        connect_timeout=4, application_name="upexflow-diagnostics-worker"
    )


def intake_signature(raw, timestamp):
    key = _read_secret("DIAGNOSTICS_HMAC_KEY_FILE")
    return hmac_new(key.encode(), str(timestamp).encode()+b"."+raw, "sha256").hexdigest()


def authorized(raw, timestamp, supplied):
    try:
        issued=int(timestamp)
        if abs(time.time()-issued)>180: return False
        if not isinstance(supplied,str) or not re.fullmatch(r"[0-9a-f]{64}",supplied):return False
        return compare_digest(intake_signature(raw,issued),supplied)
    except (ValueError,TypeError,RuntimeError,OSError):
        return False


def _access_key(identifier):
    key=_read_secret("DIAGNOSTICS_HMAC_KEY_FILE")
    return hmac_new(key.encode(),("download:"+identifier).encode(),"sha256").hexdigest()


def _record_event(cur, identifier, event_type, channel="internal", metadata=None):
    cur.execute("""INSERT INTO upex_diagnostics.events
      (event_id,submission_id,event_type,channel,metadata)
      VALUES (%s,%s,%s,%s,%s)""",
      (str(uuid.uuid4()),identifier,event_type,channel,Json(metadata or {})))


def validate_payload(value):
    if not isinstance(value,dict): raise ValueError("invalid_document")
    identifier=value.get("id")
    if not isinstance(identifier,str) or not UUID4.fullmatch(identifier):raise ValueError("invalid_id")
    front=value.get("front");locale=value.get("locale")
    if front not in FRONTS or locale not in LOCALES: raise ValueError("invalid_front")
    name=value.get("name");email=value.get("email");phone=value.get("phone","")
    if not isinstance(name,str) or not 2<=len(name.strip())<=80:raise ValueError("invalid_name")
    if not isinstance(email,str) or not MAIL.fullmatch(email) or len(email)>254:raise ValueError("invalid_email")
    if not isinstance(phone,str) or len(phone)>30:raise ValueError("invalid_phone")
    answers=value.get("answers");tracking=value.get("tracking",{})
    if not isinstance(answers,dict) or not isinstance(tracking,dict):raise ValueError("invalid_answers")
    if len(json.dumps(answers,ensure_ascii=False))>20000 or len(json.dumps(tracking))>1500:
        raise ValueError("oversized_answers")
    if value.get("consent") is not True or value.get("ai_processing_authorized") is not True:
        raise ValueError("missing_consent")
    origin=value.get("origin_page") or ""
    if not isinstance(origin,str) or len(origin)>240 or not origin.startswith("/"):
        raise ValueError("invalid_origin")
    return {
        "id":identifier.lower(),"front":front,"locale":locale,
        "name":name.strip(),"email":email.strip().lower(),"phone":phone.strip(),
        "answers":answers,"tracking":tracking,"origin_page":origin,
        "marketing_consent":value.get("marketing_consent") is True
    }


def submit(value):
    item=validate_payload(value)
    identifier=item["id"];token=_access_key(identifier)
    digest=sha256(token.encode()).hexdigest()
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""INSERT INTO upex_diagnostics.submissions (
              id,origin_page,front,locale,contact_name,contact_email,contact_phone,
              attribution,answers,consent_at,consent_version,ai_processing_authorized,
              download_token_hash,token_expires_at,retention_until,marketing_consent,marketing_consent_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),%s,TRUE,%s,
               NOW()+interval '7 days', NOW()+interval '90 days',%s,CASE WHEN %s THEN NOW() ELSE NULL END)
            ON CONFLICT (id) DO NOTHING RETURNING id""",
                (identifier,item["origin_page"],item["front"],item["locale"],
                 item["name"],item["email"],item["phone"],Json(item["tracking"]),
                 Json(item["answers"]),"hub07-2026-12-13",digest,item["marketing_consent"],item["marketing_consent"]))
            inserted=cur.fetchone()
            if inserted:
                _record_event(cur,identifier,"quiz_submitted","browser")
            else:
                cur.execute("""SELECT contact_email,download_token_hash,token_expires_at
                    FROM upex_diagnostics.submissions WHERE id=%s""",(identifier,))
                previous=cur.fetchone()
                if not previous or previous["contact_email"]!=item["email"] or previous["download_token_hash"]!=digest:
                    raise ValueError("duplicate_reference")
                if previous["token_expires_at"]<=datetime.now(timezone.utc):
                    raise ValueError("expired_reference")
        conn.commit()
        return {"ok":True,"reference":"DX-"+identifier[:8].upper(),
                "id":identifier,"access_token":token,"state":"received"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _authorized_contact(cur,identifier,token):
    if not isinstance(identifier,str) or not UUID4.fullmatch(identifier):
        return None
    if not isinstance(token,str) or not re.fullmatch("[0-9a-f]{64}",token):
        return None
    cur.execute("""SELECT id,front,locale,status,analysis,pdf_reference,contact_email,token_expires_at,
        download_token_hash FROM upex_diagnostics.submissions WHERE id=%s""",(identifier,))
    row=cur.fetchone()
    if not row or not row["download_token_hash"] or row["token_expires_at"]<=datetime.now(timezone.utc):
        return None
    if not compare_digest(row["download_token_hash"],sha256(token.encode()).hexdigest()):
        return None
    return row


def status(identifier,token):
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            row=_authorized_contact(cur,identifier,token)
            if row is None:raise PermissionError("invalid_access")
            cur.execute("""SELECT destination,state FROM upex_diagnostics.outbox
                WHERE submission_id=%s""",(identifier,))
            states={v["destination"]:v["state"] for v in cur.fetchall()}
            analysis=row["analysis"] or {}
            return {"ok":True,"reference":"DX-"+identifier[:8].upper(),
                    "state":row["status"],"front":row["front"],
                    "summary":analysis.get("resumo","") if isinstance(analysis,dict) else "",
                    "pdf_available":bool(row["pdf_reference"] and row["status"]=="pdf_ready"),
                    "email_state":states.get("email","not_queued"),
                    "desk_state":states.get("desk","not_queued")}
    finally:conn.close()


def pdf_bytes(identifier,token):
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            row=_authorized_contact(cur,identifier,token)
            if not row:raise PermissionError("invalid_access")
            if row["status"]!="pdf_ready" or not row["pdf_reference"]:
                raise FileNotFoundError("not_ready")
            path=DATA/(identifier+".pdf")
            raw=path.read_bytes()
            if len(raw)>2_000_000 or not raw.startswith(b"%PDF-"):
                raise RuntimeError("invalid_pdf")
            _record_event(cur,identifier,"pdf_download_requested","browser")
            conn.commit()
            return raw
    finally:conn.close()


def _claim():
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""WITH candidate AS (
                SELECT id FROM upex_diagnostics.submissions
                WHERE analysis_attempts < 3 AND
                ((status='received' AND next_analysis_at<=NOW())
                OR (status='failed' AND next_analysis_at<=NOW())
                OR (status='processing' AND updated_at<NOW()-interval '15 minutes'))
                ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED
            )
            UPDATE upex_diagnostics.submissions s
              SET status='processing', analysis_attempts=s.analysis_attempts+1,
                  updated_at=NOW()
              FROM candidate WHERE s.id=candidate.id
              RETURNING s.id::text,s.front,s.locale,s.answers,s.contact_name,s.contact_email,s.contact_phone,s.analysis_attempts""")
            row=cur.fetchone()
            if row:_record_event(cur,row["id"],"analysis_started")
        conn.commit()
        return dict(row) if row else None
    finally:conn.close()


def _process_one(row):
    identifier=row["id"]
    try:
        result=analyze(row["front"],row["locale"],row["answers"])
        pdf=build_pdf(identifier,row["front"],row["locale"],result,answers=row["answers"],contact_name=row.get("contact_name"),contact_email=row.get("contact_email"),contact_phone=row.get("contact_phone"))
        DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
        tmp=DATA/(identifier+"."+secrets.token_hex(4)+".tmp")
        tmp.write_bytes(pdf)
        os.chmod(tmp,0o600)
        dest=DATA/(identifier+".pdf")
        os.replace(tmp,dest)
        conn=_db()
        try:
            with conn.cursor() as cur:
                cur.execute("""UPDATE upex_diagnostics.submissions
                 SET status='pdf_ready',analysis=%s,pdf_reference=%s,
                     updated_at=NOW(),error_code=NULL WHERE id=%s""",
                     (Json(result),identifier+".pdf",identifier))
                _record_event(cur,identifier,"analysis_generated")
                _record_event(cur,identifier,"pdf_generated")
                for destination in ("email","desk"):
                    cur.execute("""INSERT INTO upex_diagnostics.outbox(submission_id,destination)
                      VALUES(%s,%s) ON CONFLICT (submission_id,destination) DO NOTHING""",
                      (identifier,destination))
            conn.commit()
        finally:conn.close()
    except Exception as e:
        error="analysis_unavailable"
        print("[diagnostics] processing failed",identifier[:8],type(e).__name__,flush=True)
        conn=_db()
        try:
            with conn.cursor() as cur:
                cur.execute("""UPDATE upex_diagnostics.submissions SET status='failed',
                  error_code=%s,updated_at=NOW(),
                  next_analysis_at=NOW()+interval '15 minutes' WHERE id=%s""",
                  (error,identifier))
                _record_event(cur,identifier,"analysis_failed",metadata={"code":error})
            conn.commit()
        finally:conn.close()


def _deliver_one():
    # Delivery is orchestrated by the existing n8n instance with its SMTP
    # credential. No direct SMTP password or Desk secrets in the dashboard.
    try:
        callback_url=_read_secret("DIAGNOSTICS_N8N_WEBHOOK_FILE")
    except RuntimeError:
        return
    from urllib.parse import urlsplit
    parsed=urlsplit(callback_url)
    if parsed.scheme!="http" or parsed.hostname!="upexflow_n8n" or parsed.port!=5678 or not parsed.path.startswith("/webhook/"):
        return
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT o.id,o.submission_id::text AS submission_id,
              s.contact_name,s.contact_email,s.locale,s.front,s.analysis
              FROM upex_diagnostics.outbox o JOIN upex_diagnostics.submissions s
                ON s.id=o.submission_id
              WHERE o.destination='email' AND (
                  (o.state IN ('pending','failed') AND o.next_attempt_at<=NOW())
                  OR (o.state='processing' AND o.last_attempt_at<NOW()-interval '30 minutes')
                ) AND o.attempts<3
                AND s.status='pdf_ready'
              ORDER BY o.id LIMIT 1 FOR UPDATE OF o SKIP LOCKED""")
            row=cur.fetchone()
            if not row:
                conn.rollback();return
            delivery_token=secrets.token_hex(32)
            cur.execute("""UPDATE upex_diagnostics.outbox
               SET state='processing',attempts=attempts+1,last_attempt_at=NOW(),
                   updated_at=NOW(),delivery_token_hash=%s,
                   next_attempt_at=NOW()+interval '20 minutes'
               WHERE id=%s""",(sha256(delivery_token.encode()).hexdigest(),row["id"]))
            payload=dict(row);payload["delivery_token"]=delivery_token
        conn.commit()
    finally:conn.close()
    identifier=payload["submission_id"]
    try:
        msg={"submission_id":identifier,"delivery_token":payload["delivery_token"]}
        raw=json.dumps(msg,ensure_ascii=False).encode("utf-8")
        req=Request(callback_url, data=raw,
                    headers={"Content-Type":"application/json"},method="POST")
        with urlopen(req,timeout=12) as response:
            if response.status not in (200,201,202):raise RuntimeError("webhook_not_accepted")
    except Exception:
        conn=_db()
        try:
            with conn.cursor() as cur:
                cur.execute("""UPDATE upex_diagnostics.outbox SET state='failed',
                  last_error_code='delivery_trigger_failed',updated_at=NOW(),
                  next_attempt_at=NOW()+interval '20 minutes'
                  WHERE submission_id=%s AND destination='email'
                  AND state='processing'""",(identifier,))
                _record_event(cur,identifier,"email_failed",metadata={"code":"delivery_trigger_failed"})
            conn.commit()
        finally:conn.close()


def delivery_payload(value):
    """n8n resolves the private PDF only after validating a one-use dispatch token."""
    identifier=value.get("submission_id","")
    token=value.get("delivery_token","")
    if not isinstance(identifier,str) or not UUID4.fullmatch(identifier):
        raise ValueError("invalid_reference")
    if not isinstance(token,str) or not re.fullmatch(r"[0-9a-f]{64}",token):
        raise ValueError("invalid_token")
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT o.state,o.delivery_token_hash,s.contact_name,
                  s.contact_email,s.front,s.locale,s.analysis,s.answers,s.status
                FROM upex_diagnostics.outbox o
                JOIN upex_diagnostics.submissions s ON s.id=o.submission_id
                WHERE o.submission_id=%s AND o.destination='email'""",(identifier,))
            row=cur.fetchone()
        if not row or row["state"]!="processing" or row["status"]!="pdf_ready" or not row["delivery_token_hash"]:
            raise PermissionError("dispatch_not_authorized")
        if not compare_digest(row["delivery_token_hash"],sha256(token.encode()).hexdigest()):
            raise PermissionError("invalid_token")
        pdf=(DATA/(identifier+".pdf")).read_bytes()
        if len(pdf)>2_000_000 or not pdf.startswith(b"%PDF-"):
            raise RuntimeError("invalid_pdf")
        name=html.escape(row["contact_name"])
        reference="DX-"+identifier[:8].upper()
        front=row["front"]
        analysis=row["analysis"] or {}
        summary=html.escape(str(analysis.get("resumo",""))[:420])
        titles={
          "pt-br":("Seu diagnóstico inicial UpexFlow","Olá","Este diagnóstico foi elaborado a partir das respostas que você compartilhou. É um primeiro passo e poderá ser aprofundado em conjunto.","Gostaríamos de conhecer melhor suas necessidades e construir uma ótima parceria."),
          "en":("Your initial UpexFlow assessment","Hello","This first assessment is based on your answers and may be refined in a conversation.","We hope to explore your needs and build a great partnership."),
          "es":("Tu diagnóstico inicial UpexFlow","Hola","Este diagnóstico inicial se basa en tus respuestas y puede profundizarse en una conversación.","Esperamos conocer tus necesidades y construir una excelente alianza.")
        }
        subject,hello,intro,closing=titles[row["locale"]]
        cta_label,cta_url=diagnostic_cta(front,row["locale"],reference,row["answers"] or {})
        body=("<div style='background:#f5f1e9;padding:26px;font:15px/1.6 Arial,sans-serif;color:#222'>"
              "<div style='max-width:650px;margin:auto;background:#fff;padding:28px;border:1px solid #d0bd9f'>"
              "<h2 style='font-family:Georgia;color:#23272b'>Upex<span style='color:#a28458'>Flow</span></h2>"
              "<h3>"+html.escape(subject)+"</h3>"
              "<p>"+html.escape(hello)+", "+name+".</p>"
              "<p>"+html.escape(intro)+"</p><p>"+summary+"</p><p>"+html.escape(closing)+"</p>"
              "<p><a style='display:inline-block;background:#1b242a;color:#ffffff;padding:12px 18px;text-decoration:none;border-radius:4px' href='"+html.escape(cta_url,quote=True)+"'>"+html.escape(cta_label)+"</a></p>"
              "<p>PDF em anexo · "+reference+"</p>"
              "<small>Contato: contact@upexflow.com. Este e-mail é a entrega do diagnóstico solicitado.</small>"
              "</div></div>")
        return {"submission_id":identifier,"delivery_token":token,
                "email":row["contact_email"],"subject":subject+" · "+reference,
                "html":body,"pdf_base64":base64.b64encode(pdf).decode(),
                "reference":reference,"from_email":"UpexFlow <contact@upexflow.com>"}
    finally:
        conn.close()


def acknowledge(value):
    identifier=value.get("submission_id","")
    token=value.get("delivery_token","")
    if not isinstance(identifier,str) or not UUID4.fullmatch(identifier):
        raise ValueError("invalid_reference")
    if not isinstance(token,str) or not re.fullmatch(r"[0-9a-f]{64}",token):
        raise ValueError("invalid_token")
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT id,delivery_token_hash,state FROM upex_diagnostics.outbox
                 WHERE submission_id=%s AND destination='email' FOR UPDATE""",(identifier,))
            row=cur.fetchone()
            if not row or not row["delivery_token_hash"] or not compare_digest(row["delivery_token_hash"],sha256(token.encode()).hexdigest()):
                raise PermissionError("invalid_receipt")
            if row["state"]=="accepted":return {"ok":True,"state":"accepted"}
            cur.execute("""UPDATE upex_diagnostics.outbox SET state='accepted',
                 updated_at=NOW(),last_error_code=NULL WHERE id=%s""",(row["id"],))
            _record_event(cur,identifier,"email_accepted","email")
        conn.commit()
        return {"ok":True,"state":"accepted"}
    finally:conn.close()


def purge_expired():
    """Apply the 90-day record retention and remove associated private PDFs."""
    conn=_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""DELETE FROM upex_diagnostics.submissions
                WHERE id IN (
                  SELECT id FROM upex_diagnostics.submissions
                  WHERE retention_until<NOW()
                  ORDER BY retention_until LIMIT 50 FOR UPDATE SKIP LOCKED
                ) RETURNING id::text""")
            ids=[item["id"] for item in cur.fetchall()]
        conn.commit()
    except Exception:
        conn.rollback();raise
    finally:
        conn.close()
    for identifier in ids:
        try:
            (DATA/(identifier+".pdf")).unlink(missing_ok=True)
        except OSError:
            print("[diagnostics] pdf cleanup unavailable",identifier[:8],flush=True)
    return len(ids)


def run_worker():
    last_cleanup=0
    while True:
        try:
            if time.monotonic()-last_cleanup>=3600:
                purge_expired()
                last_cleanup=time.monotonic()
            item=_claim()
            if item:_process_one(item)
            _deliver_one()
            from diagnostics_desk import desk_dispatch
            desk_dispatch(_db, _read_secret)
        except Exception as e:
            print("[diagnostics] worker unavailable",type(e).__name__,flush=True)
        time.sleep(8)


def start_worker():
    try:
        _read_secret("DIAGNOSTICS_DB_WRITE_PASSWORD_FILE")
        _read_secret("DIAGNOSTICS_HMAC_KEY_FILE")
    except (RuntimeError,OSError):
        print("[diagnostics] worker disabled: missing configuration",flush=True)
        return
    threading.Thread(target=run_worker,name="upex-diagnostics",daemon=True).start()
