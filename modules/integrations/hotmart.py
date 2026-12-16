"""Hotmart webhook receiver for staging, disabled until HOTTOK is configured.

The only valid authentication is X-HOTMART-HOTTOK with a verified per-account
secret. No personal payload, emails, customer data or raw transaction IDs are
persisted. This receiver does not send emails or call n8n, which remains owner
of the active cart recovery workflow.
"""
import hashlib
import hmac
import json
import os
import re

HEADER="X-HOTMART-HOTTOK"
ALLOWED_EVENTS=frozenset({
    "PURCHASE_APPROVED","PURCHASE_REFUNDED","PURCHASE_CHARGEBACK",
    "PURCHASE_CANCELED","PURCHASE_COMPLETE",
    "PURCHASE_DELAYED","PURCHASE_OUT_OF_SHOPPING_CART"
})


def validate(header_value,body,secret=None):
    secret=secret if secret is not None else os.environ.get("INTELLIGENCE_HOTMART_HOTTOK","")
    if not secret or len(secret)<8:
        return 503,{"error":"hotmart_receiver_not_configured"},None
    if not header_value or not hmac.compare_digest(str(header_value),secret):
        return 401,{"error":"unauthorized"},None
    try:
        doc=json.loads(body)
        if not isinstance(doc,dict):
            raise ValueError
        name=str(doc.get("event","")).strip().upper()
        if name not in ALLOWED_EVENTS:
            return 202,{"status":"ignored","reason":"event_not_supported"},None
        raw=doc.get("data")
        product=(raw or {}).get("product") or {}
        purchase=(raw or {}).get("purchase") or {}
        product_id=str(product.get("id",""))
        transaction=str(purchase.get("transaction","")).strip()
        delivery=str(doc.get("id","")).strip()
        if (not re.fullmatch(r"[0-9]{1,24}",product_id)
            or not 4<=len(transaction)<=100
            or not 8<=len(delivery)<=180):
            return 422,{"error":"invalid_hotmart_contract"},None
        if any(c.isspace() for c in (transaction+delivery)):
            return 422,{"error":"invalid_hotmart_contract"},None
    except (ValueError,TypeError,AttributeError,KeyError,json.JSONDecodeError):
        return 422,{"error":"invalid_hotmart_contract"},None
    # HMAC pseudonymization prevents exposing transaction or event identifiers.
    key=secret.encode("utf-8")
    digest=lambda x:hmac.new(key,x.encode("utf-8"),hashlib.sha256).hexdigest()
    return 200,{"status":"valid"},{
        "delivery_digest":digest(delivery),
        "transaction_digest":digest(transaction),
        "product_external_id":product_id,
        "event_type":name
    }


def receive(header_value,body,db,secret=None):
    status,response,normalized=validate(header_value,body,secret)
    if normalized is None:
        return status,response
    # Do not guess campaign attribution merely from shared Hotmart product ID.
    rows=db("""INSERT INTO marketing.commerce_notifications
             (delivery_digest,transaction_digest,product_external_id,event_type)
             VALUES (%s,%s,%s,%s)
             ON CONFLICT (delivery_digest) DO NOTHING RETURNING id""",
            (normalized["delivery_digest"],normalized["transaction_digest"],
             normalized["product_external_id"],normalized["event_type"]))
    return 202,{"status":"recorded" if rows else "duplicate",
                "attribution":"unattributed",
                "email_dispatch":False}


def summary(db,days):
    rows=db("""SELECT product_external_id,event_type,
                  COUNT(*)::integer AS notifications,
                  COUNT(DISTINCT transaction_digest)::integer AS unique_transactions
               FROM marketing.commerce_notifications
               WHERE received_at>=NOW()-(%s::integer * interval '1 day')
               GROUP BY product_external_id,event_type
               ORDER BY product_external_id,event_type""",(days,))
    return {"source":"verified_hotmart_notifications","days":days,
            "unique_approved_purchases_verified":False,
            "caveat":"Transações por status não representam vendas líquidas e não possuem atribuição por campanha.",
            "rows":rows}
