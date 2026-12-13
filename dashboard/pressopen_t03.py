"""Isolated, read-only PressOpen/Travessas reporting for T01 and T03.

The Meta account and PressOpen pixel belong to Leonardo's portfolio; they are
NOT product identities and never grant access to Trade's commercial database.
No cross-session joining, e-mail matching or inferred purchase attribution.
"""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import os

PORTFOLIO = "350666871461151"
ACCOUNT = "1664444068796205"
MAIN_PRODUCT = 9229361
BUMP_PRODUCT = 9229513
CAMPAIGNS = {
    "t01": {
        "id": "120252955674340548", "utm": "pressopen_travessas_t01",
        "name": "T01 · Vendas · histórico", "objective": "vendas",
        "status": "Histórico encerrado", "budget_brl": 40.0,
        "historical_spend_brl": 23.41,
        "start": "2026-12-12T00:00:00-03:00",
        "end": "2026-12-13T23:59:59-03:00",
        "creatives": {"a_emocional": "pt01a", "b_pratico": "pt01b"},
    },
    "t03": {
        "id": "120252974321800548", "utm": "pressopen_travessas_t03",
        "name": "T03 · Tráfego · C + D", "objective": "visitas_lp",
        "status": "Campanha nova", "budget_brl": 40.0,
        "historical_spend_brl": None,
        "start": "2026-12-13T13:54:00-03:00",
        "end": "2026-12-16T23:59:00-03:00",
        "creatives": {"c_escolha": "pt03c", "d_valor": "pt03d"},
    },
}
APPROVED = {"PURCHASE_APPROVED", "PURCHASE_COMPLETE"}
VOID = {"PURCHASE_REFUNDED", "PURCHASE_CHARGEBACK", "PURCHASE_CANCELED"}
ABANDON = "PURCHASE_OUT_OF_SHOPPING_CART"


def _password():
    password = os.environ.get("PRESSOPEN_INTELLIGENCE_DB_PASSWORD", "").strip()
    if password:
        return password
    filename = os.environ.get("PRESSOPEN_INTELLIGENCE_DB_PASSWORD_FILE", "").strip()
    file = Path(filename) if filename else None
    if not file or not file.is_file() or file.stat().st_size > 4096:
        raise RuntimeError("PressOpen reader credential not provisioned")
    password = file.read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError("PressOpen reader credential empty")
    return password


def connect_db():
    import psycopg2
    return psycopg2.connect(
        host=os.environ.get("PRESSOPEN_INTELLIGENCE_DB_HOST", "projects-upexflow-products-db"),
        port=int(os.environ.get("PRESSOPEN_INTELLIGENCE_DB_PORT", "5432")),
        dbname="pressopen_analytics",
        user=os.environ.get("PRESSOPEN_INTELLIGENCE_DB_USER", "pressopen_intelligence_reader"),
        password=_password(), connect_timeout=5,
        application_name="intelligence-pressopen-readonly")


def origin_creative(row, campaign):
    src = str(row.get("origin_src") or "")
    sck = str(row.get("origin_sck") or "")
    xcod = str(row.get("xcod") or "")
    if src != campaign["utm"]:
        return None
    for creative, code in campaign["creatives"].items():
        if sck and sck != campaign["utm"] + "__" + creative:
            continue
        if xcod and xcod != code:
            continue
        if sck or xcod:
            return creative
    return None


def _blank():
    return dict(visits=0, scroll_25=0, scroll_50=0, scroll_75=0,
                scroll_100=0, checkout_click=0, events_without_page_view=0,
                abandon_events=0, approved_products=0, approved_bumps=0,
                refund_products=0, refund_bumps=0, gross_brl_observed=None)


def journeys(rows, campaign):
    stats = {c: _blank() for c in campaign["creatives"]}
    sessions = defaultdict(dict)
    for row in rows:
        creative = row["creative"]
        if creative not in stats:
            continue
        visit = sessions[creative].setdefault(str(row["visit_id"]),
                                              {"arrived": False, "scroll": 0,
                                               "checkout": False})
        event = row["event"]
        if event == "page_view":
            visit["arrived"] = True
        elif event == "checkout_click":
            visit["checkout"] = True
        elif event.startswith("scroll_"):
            try:
                visit["scroll"] = max(visit["scroll"], int(event[7:]))
            except ValueError:
                pass
        visit["scroll"] = max(visit["scroll"], int(row.get("scroll_percent") or 0))
    for creative, visits in sessions.items():
        for visit in visits.values():
            if not visit["arrived"]:
                stats[creative]["events_without_page_view"] += 1
                continue
            stats[creative]["visits"] += 1
            stats[creative]["checkout_click"] += int(visit["checkout"])
            for threshold in (25, 50, 75, 100):
                stats[creative]["scroll_" + str(threshold)] += int(visit["scroll"] >= threshold)
    return stats


def commerce(rows, campaign):
    stats = {c: _blank() for c in campaign["creatives"]}
    start = datetime.fromisoformat(campaign["start"])
    end = datetime.fromisoformat(campaign["end"])
    transactions = defaultdict(list)
    for row in rows:
        pid = int(row["product_id"])
        if pid not in (MAIN_PRODUCT, BUMP_PRODUCT):
            continue
        when = row["occurred_at"]
        if row["event_type"] == ABANDON and start <= when <= end:
            creative = origin_creative(row, campaign)
            if creative:
                stats[creative]["abandon_events"] += 1
        txn = row.get("transaction_hash")
        if txn:
            transactions[(pid, txn)].append(row)
    for (pid, _), tx_events in transactions.items():
        tx_events.sort(key=lambda x: (x["occurred_at"], x["received_at"]), reverse=True)
        valid_origin = next((origin_creative(e, campaign) for e in tx_events
                             if origin_creative(e, campaign)), None)
        if valid_origin is None:
            continue
        # Approval must occur inside the selected campaign window. Refund can follow.
        if not any(e["event_type"] in APPROVED and
                   start <= e["occurred_at"] <= end for e in tx_events):
            continue
        latest = tx_events[0]["event_type"]
        key = "bumps" if pid == BUMP_PRODUCT else "products"
        if latest in APPROVED:
            stats[valid_origin]["approved_" + key] += 1
            # Webhook totals may include the cart/order bump; never present
            # a value as per-item revenue without independently verifying it.
        elif latest in VOID:
            stats[valid_origin]["refund_" + key] += 1
    return stats


def _origin_schema(cur):
    cur.execute("""SELECT column_name FROM information_schema.columns
        WHERE table_schema='public' AND table_name='analytics_hotmart_events'""")
    available = {row[0] for row in cur.fetchall()}
    required = {"event_id","event_type","product_id","xcod","transaction_hash",
                "occurred_at","received_at","origin_src","origin_sck"}
    return required <= available


def report(key="t03", connect=connect_db):
    if key not in CAMPAIGNS:
        raise ValueError("Invalid PressOpen campaign")
    selected = CAMPAIGNS[key]
    start, end = (datetime.fromisoformat(selected[p]) for p in ("start", "end"))
    connection = connect()
    try:
        connection.set_session(readonly=True, autocommit=False)
        with connection.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout = '8500ms'")
            cur.execute("""SELECT visit_id::text,event,creative,scroll_percent
                FROM public.analytics_events
                WHERE campaign=%s AND creative=ANY(%s::text[])
                  AND happened_at BETWEEN %s AND %s
                ORDER BY happened_at,id LIMIT 20001""",
                (selected["utm"], list(selected["creatives"]), start, end))
            raw = cur.fetchall()
            if len(raw) > 20000:
                raise RuntimeError("Event cap exceeded; refuse partial aggregates")
            events = [dict(zip(("visit_id","event","creative","scroll_percent"), r))
                      for r in raw]
            mapped = journeys(events, selected)
            has_origin = _origin_schema(cur)
            mapped_commerce = None
            if has_origin:
                cur.execute("""SELECT event_id,event_type,product_id,xcod,
                    transaction_hash,occurred_at,received_at,origin_src,origin_sck
                    FROM public.analytics_hotmart_events
                    WHERE product_id=ANY(%s::bigint[]) AND occurred_at >= %s
                    ORDER BY occurred_at,event_id LIMIT 20001""",
                    ([MAIN_PRODUCT, BUMP_PRODUCT], start))
                raw = cur.fetchall()
                if len(raw) > 20000:
                    raise RuntimeError("Commerce cap exceeded; refuse partial aggregates")
                keys=("event_id","event_type","product_id","xcod","transaction_hash",
                      "occurred_at","received_at","origin_src","origin_sck")
                mapped_commerce = commerce([dict(zip(keys, r)) for r in raw], selected)
        return {
            "state": "ok", "portfolio_id": PORTFOLIO, "account_id": ACCOUNT,
            "product_key": "travessas-que-encantam",
            "selected_campaign": key, "campaign_id": selected["id"],
            "campaign_name": selected["name"],
            "campaign_objective": selected["objective"],
            "campaign_status_label": selected["status"],
            "campaign_utm": selected["utm"],
            "window_start": start.isoformat(), "window_end": end.isoformat(),
            "budget_limit_brl": selected["budget_brl"],
            "historical_spend_brl": selected["historical_spend_brl"],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "analytics": mapped, "commerce": mapped_commerce,
            "hotmart_state": "available" if mapped_commerce is not None
                             else "origin_migration_required",
            "notes": [
                "Visitas são sessões com page_view medido e consentido, não pessoas únicas.",
                "Cliques Meta e LPV Meta não equivalem a page_view do Intelligence.",
                "Abandono só quando notificado pela Hotmart com origem exata.",
                "Bump sem origem própria não será atribuído automaticamente.",
                "Valor por item não confirmado no webhook: não inferir receita.",
            ],
        }
    finally:
        connection.close()
