"""Exact-campaign, read-only analytics query for UpexFlow Intelligence."""
from datetime import datetime, timezone, timedelta
from collections import Counter, defaultdict
from pathlib import Path
import os
import re

import psycopg2
from psycopg2.extras import RealDictCursor
from conversion_radar import aggregate as aggregate_conversion_radar

CAMPAIGN_T02 = "mapa_criterio_v2_202612"
T02_ADS = [
    "120252960922250503",
    "120252961125870503",
    "120252961225530503",
    "120252961190100503",
]
CAMPAIGN_T03 = "mapa_criterio_t03_202612"
T03_ADS = [
    "120252999997120503",
    "120253000388110503",
]
CAMPAIGN_T04 = "mapa_criterio_t04_202612"
T04_ADS = ["120253025799700503", "120253025774020503"]
CAMPAIGN_T05_BR = "mapa_criterio_t05_br_202612"
T05_BR_ADS = ["120253103353010503", "120253103343250503"]
CAMPAIGN_T05_ES = "mapa_criterio_t05_latam_202612"
T05_ES_ADS = ["120253103368230503", "120253103375560503"]
CAMPAIGN_ADS = {CAMPAIGN_T02: T02_ADS, CAMPAIGN_T03: T03_ADS, CAMPAIGN_T04: T04_ADS, CAMPAIGN_T05_BR: T05_BR_ADS, CAMPAIGN_T05_ES: T05_ES_ADS}
VALID = re.compile(r"^[A-Za-z0-9_.-]{2,100}$")


def _parse(iso):
    return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))


def _db_connect():
    password = os.environ.get("INTELLIGENCE_DB_PASSWORD", "").strip()
    if not password:
        password_file = os.environ.get("INTELLIGENCE_DB_PASSWORD_FILE", "").strip()
        if not password_file:
            raise RuntimeError("Database credential is not configured")
        password_path = Path(password_file)
        if not password_path.is_file() or password_path.stat().st_size > 4096:
            raise RuntimeError("Database credential file is missing or invalid")
        password = password_path.read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError("Database credential is empty")
    return psycopg2.connect(
        host=os.environ.get("INTELLIGENCE_DB_HOST", "projects-upexflow-products-db"),
        port=int(os.environ.get("INTELLIGENCE_DB_PORT", "5432")),
        dbname=os.environ.get("INTELLIGENCE_DB_NAME", "mapa_analytics"),
        user=os.environ.get("INTELLIGENCE_DB_USER", "upexflow_intelligence_reader"),
        password=password,
        connect_timeout=5,
        application_name="upexflow-intelligence-readonly",
        sslmode=os.environ.get("INTELLIGENCE_DB_SSLMODE", "prefer"),
    )


def query_campaign(campaign, since, days):
    if not VALID.fullmatch(campaign) or campaign not in CAMPAIGN_ADS:
        raise ValueError("Identificador de campanha não autorizado")
    if days not in (1, 3, 7, 14):
        raise ValueError("Janela inválida")
    dt = _parse(since)
    if dt.tzinfo is None:
        raise ValueError("Timezone obrigatório")

    xcodes = [("ml" if campaign == CAMPAIGN_T05_ES else "ma") + ad_id for ad_id in CAMPAIGN_ADS[campaign]]
    product_id = 9205660 if campaign == CAMPAIGN_T05_ES else 9097865
    return _query_campaign(campaign, dt, days, xcodes, product_id, _db_connect)


def _query_campaign(campaign, dt, days, xcodes, product_id, connect, *, ad_ids=None, aliases=None):
    conn = connect()
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout = '8500ms'")
            # Preserve legacy queries; discovered campaigns require both
            # a verified campaign alias and a verified ad ID in the same product.
            # Trade-only product-wide scope: the database contains only Trade landing events.
            # Crucially, this option is NOT available to MAPA or to campaigns.
            all_trade = product_id == 4083679 and campaign == "__trade_all__" and ad_ids is None
            where = ("TRUE" if all_trade else
                     "campaign = %s" if ad_ids is None else
                     "campaign = ANY(%s::text[]) AND creative = ANY(%s::text[])")
            params = ((dt,days) if all_trade else
                      (campaign,dt,days) if ad_ids is None else
                      (list(aliases or [campaign]),list(ad_ids),dt,days))
            cur.execute(
                """
                SELECT visit_id::text AS visit_id, event, channel, campaign,
                       creative, slot, device, scroll_percent, active_ms,
                       landing_version, happened_at
                FROM public.analytics_events
                WHERE """ + where + """
                  AND happened_at >= GREATEST(%s::timestamptz,
                                               NOW() - (%s::int * interval '1 day'))
                ORDER BY happened_at ASC, id ASC
                LIMIT 20001
                """,
                params,
            )
            events = cur.fetchall()
            cur.execute(
                """
                SELECT event_type, xcod AS origin_code, COUNT(*)::int AS events
                FROM public.analytics_hotmart_events
                WHERE product_id = ANY(%s::bigint[])
                  AND xcod = ANY(%s::text[])
                  AND occurred_at >= GREATEST(%s::timestamptz,
                                               NOW() - (%s::int * interval '1 day'))
                GROUP BY event_type, xcod
                ORDER BY events DESC
                LIMIT 100
                """,
                ([4083679,9217099,9217282] if product_id == 4083679 else [product_id], xcodes, dt, days),
            )
            hotmart = cur.fetchall()
            unattributed_context, unattributed_by_variant = {}, []
            if product_id == 9097865:
                # Separate diagnostics: never merge unattributed traffic into this campaign.
                cur.execute(
                    """
                    SELECT
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='page_view')::int AS visits,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='checkout_click')::int AS checkout_visits,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_start')::int AS scroll_started
                    FROM public.analytics_events
                    WHERE campaign = ''
                      AND happened_at >= GREATEST(%s::timestamptz,
                                                   NOW() - (%s::int * interval '1 day'))
                    """,
                    (dt, days),
                )
                unattributed_context = dict(cur.fetchone())
                # These measurements are explicitly excluded from the selected ad campaign.
                cur.execute(
                    """
                    SELECT
                      CASE
                        WHEN landing_version LIKE 'mapa-lp-appfirst-%%' THEN 'previsualizacao'
                        WHEN landing_version LIKE 'mapa-appfirst-%%' THEN 'oficial_compacta'
                        ELSE 'outras_versoes'
                      END AS page_group,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='page_view')::int AS visits,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='checkout_click')::int AS checkout_visits,
                      COUNT(*) FILTER (WHERE event='checkout_click')::int AS checkout_events,
                      COUNT(*) FILTER (WHERE event='checkout_click'
                                       AND happened_at >= NOW()-interval '1 hour')::int AS checkout_last_hour,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_start')::int AS scroll_started,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_25')::int AS scroll_25,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_50')::int AS scroll_50,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_75')::int AS scroll_75,
                      COUNT(DISTINCT visit_id) FILTER (WHERE event='scroll_100')::int AS scroll_100,
                      TO_CHAR(MAX(happened_at) FILTER (WHERE event='checkout_click')
                              AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI:SS') AS last_checkout_brt
                    FROM public.analytics_events
                    WHERE campaign = ''
                      AND happened_at >= GREATEST(%s::timestamptz,
                                                   NOW() - (%s::int * interval '1 day'))
                    GROUP BY page_group
                    ORDER BY checkout_events DESC, visits DESC
                    LIMIT 5
                    """,
                    (dt, days),
                )
                unattributed_by_variant = [dict(row) for row in cur.fetchall()]
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if len(events) >= 20001:
        raise RuntimeError("A amostra ultrapassou 20 mil eventos; métricas parciais foram bloqueadas.")

    for event in events:
        event["happened_at"] = event["happened_at"].astimezone(timezone.utc).isoformat()

    visits = {}
    for event in events:
        visit_id = event["visit_id"]
        if visit_id not in visits:
            visits[visit_id] = {
                "visit_id": visit_id,
                "started_at": event["happened_at"],
                "channel": event.get("channel") or "",
                "campaign": (event.get("campaign") or "(sem UTM)") if all_trade else campaign,
                "creative": event.get("creative") or "",
                "device": event.get("device") or "other",
                "landing_version": event.get("landing_version") or "",
                "app_interest_click": 0,
                "scroll_100": 0,
                "offer_click": 0,
                "max_scroll": 0,
                "max_active_ms": 0,
                "checkout_click": 0,
                "exit_seen": 0,
                "engaged_10": 0,
                "engaged_30": 0,
                "scroll_start": 0,
                "scroll_5": 0,
                "scroll_10": 0,
                "scroll_25": 0,
                "scroll_50": 0,
                "scroll_75": 0,
                "scroll_90": 0,
                "arrived": 0,
                "quick_exit": 0,
                "elapsed_ms": 0,
                "exit_active_ms": None,
                "exited_at": None,
            }
        row = visits[visit_id]
        event_name = event["event"]
        if event_name == "page_view":
            row["arrived"] = 1
        if event_name in (
            "checkout_click", "page_exit", "engaged_10", "engaged_30",
            "scroll_start", "scroll_5", "scroll_10",
            "scroll_25", "scroll_50", "scroll_75", "scroll_90",
            "scroll_100", "app_interest_click", "offer_click",
        ):
            row[{"page_exit": "exit_seen"}.get(event_name, event_name)] = 1
        row["max_scroll"] = max(row["max_scroll"], int(event.get("scroll_percent") or 0))
        row["max_active_ms"] = max(row["max_active_ms"], int(event.get("active_ms") or 0))
        if event_name == "page_exit":
            row["exited_at"] = event["happened_at"]
            row["exit_active_ms"] = int(event.get("active_ms") or 0)

    good = [visit for visit in visits.values() if visit["arrived"]]
    for visit in good:
        start = _parse(visit["started_at"])
        stop = _parse(visit["exited_at"]) if visit["exited_at"] else start
        visit["elapsed_ms"] = max(0, int((stop - start).total_seconds() * 1000))
        visit["quick_exit"] = int(
            bool(
                visit["exit_seen"]
                and visit["exit_active_ms"] is not None
                and visit["exit_active_ms"] < 5000
                and visit["elapsed_ms"] < 5000
                and visit["max_scroll"] < 25
                and not visit["checkout_click"]
                and not visit["app_interest_click"]
                and not visit["offer_click"]
            )
        )

    summary = {
        "visits": len(good),
        "quick_exit_observed": sum(visit["quick_exit"] for visit in good),
    }
    for key in (
        "engaged_10", "engaged_30", "scroll_start", "scroll_5", "scroll_10", "scroll_25", "scroll_50", "scroll_75",
        "scroll_90", "scroll_100", "app_interest_click", "checkout_click", "exit_seen",
    ):
        summary[key] = sum(visit[key] for visit in good)

    if product_id == 4083679 or ad_ids is not None:
        # Observed depth, including movements below the first 5% bucket.
        # Only page_view-backed visits are eligible; orphan exits stay excluded.
        summary["max_scroll_percent"] = max((v["max_scroll"] for v in good), default=0)
        summary["avg_scroll_percent"] = round(
            sum(v["max_scroll"] for v in good) / len(good), 1
        ) if good else 0.0
        for threshold in (5, 10, 25, 30, 40, 50, 75, 90, 100):
            summary["scroll_" + str(threshold)] = sum(v["max_scroll"] >= threshold for v in good)
        summary["offer_click"] = sum(v["offer_click"] for v in good)
        summary["without_checkout_click"] = sum(not v["checkout_click"] for v in good)
        summary["exit_without_checkout_observed"] = sum(bool(v["exit_seen"] and not v["checkout_click"]) for v in good)

    by_source = defaultdict(lambda: {"visits": 0, "checkout_click": 0, "scroll_50": 0})
    daily = defaultdict(lambda: {"visits": 0, "checkout_click": 0})
    for visit in good:
        source_key = (
            visit["channel"] or "direct_or_unknown",
            visit["campaign"] if all_trade else campaign,
            visit["creative"] or "unattributed",
        )
        aggregate = by_source[source_key]
        aggregate["visits"] += 1
        aggregate["checkout_click"] += visit["checkout_click"]
        aggregate["scroll_50"] += visit["scroll_50"]
        day = _parse(visit["started_at"]).astimezone(
            timezone(timedelta(hours=-3))
        ).strftime("%Y-%m-%d")
        daily[day]["visits"] += 1
        daily[day]["checkout_click"] += visit["checkout_click"]

    sources = [
        {"channel": channel, "campaign": campaign_name, "creative": creative, **aggregate}
        for (channel, campaign_name, creative), aggregate in by_source.items()
    ]
    sources.sort(key=lambda item: -item["visits"])
    latest = sorted(good, key=lambda item: item["started_at"], reverse=True)[:120]
    latest_ids = {visit["visit_id"] for visit in latest}
    detailed = [
        {
            key: event[key]
            for key in (
                "visit_id", "happened_at", "event", "slot",
                "scroll_percent", "active_ms", "device", "landing_version",
            )
        }
        for event in events
        if event["visit_id"] in latest_ids
    ][:1600]

    versions = defaultdict(
        lambda: {
            "visits": 0, "app_interest_click": 0, "checkout_click": 0,
            "scroll_start": 0, "scroll_5": 0, "scroll_10": 0,
            "scroll_25": 0, "scroll_50": 0, "scroll_75": 0,
            "scroll_90": 0, "scroll_100": 0,
        }
    )
    for visit in good:
        version = versions[visit["landing_version"] or "unknown"]
        version["visits"] += 1
        for key in (
            "app_interest_click", "checkout_click", "scroll_start", "scroll_5", "scroll_10", "scroll_25", "scroll_50",
            "scroll_75", "scroll_90", "scroll_100",
        ):
            version[key] += visit[key]

    accepted = {visit["visit_id"] for visit in good}
    groups = defaultdict(set)
    counts = Counter()
    for event in events:
        if event["visit_id"] in accepted and event["event"] in (
            "section_view", "checkout_click", "app_interest_click", "theme_view", "offer_click", "cta_click",
        ):
            key = (
                event["event"], event.get("slot") or "",
                event.get("landing_version") or "",
            )
            groups[key].add(event["visit_id"])
            counts[key] += 1
    breakdown = [
        {
            "event": key[0],
            "slot": key[1],
            "landing_version": key[2],
            "visits": len(visit_ids),
            "events": counts[key],
        }
        for key, visit_ids in groups.items()
    ]

    # Exact aggregate from the full, ordered event result: no 120-visit detail cap.
    # This has no external API cost, no additional SQL and no visit identifiers in output.
    radar = aggregate_conversion_radar(events, good, hotmart)
    now = datetime.now(timezone.utc).isoformat()
    return {
        "conversion_radar": radar,
        "unattributed_context": unattributed_context,
        "unattributed_by_variant": unattributed_by_variant,
        "by_version": [
            {"landing_version": key, **value} for key, value in versions.items()
        ],
        "event_breakdown": breakdown,
        "campaign": campaign,
        "since": dt.isoformat(),
        "window_days": days,
        "generated_at": now,
        "scope": "exact_campaign",
        "complete_aggregates": True,
        "detail_complete": len(good) <= 120,
        "summary": summary,
        "by_source": sources,
        "by_day": [
            {"day": key, **daily[key]} for key in sorted(daily, reverse=True)
        ],
        "recent_visits": latest,
        "visit_events": detailed,
        "hotmart_analytics_events": [
            {"event_type": row["event_type"], "origin_code": row["origin_code"], "events": row["events"]}
            for row in hotmart
        ],
        "note": (
            "Indicadores agregados exatos para a chave de campanha + data inicial. "
            "Máximo 14 dias pela retenção. Detalhes limitados a 120 visitas e 1600 eventos; "
            "eventos Hotmart somente com xcod exclusivo dos anúncios da campanha selecionada."
        ),
    }
