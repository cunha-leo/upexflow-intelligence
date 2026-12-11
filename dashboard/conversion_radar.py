"""MAPA Conversion Radar — deterministic, aggregated, read-only campaign analysis.

Consumes the already-scoped first-party event stream in chronological SQL order.
Never returns visit_id, purchaser identity, xcod, raw event rows or guessed sales.
"""
from collections import defaultdict

EXPLORATION_EVENTS = frozenset({
    "app_interest_click",
    "engaged_10",
    "engaged_30",
    "scroll_25",
    "scroll_30",
    "scroll_40",
    "offer_click",
    "scroll_50",
    "scroll_75",
    "scroll_90",
    "scroll_100",
})
# The landing emits section_view on viewport intersection, including the hero at load.
# A visible first fold is not evidence of exploration beyond the entry experience.
FIRST_FOLD_SECTIONS = frozenset({"topo", "hero", "dor", "inicio", "cabecalho", "header"})


def aggregate(events, arrived_visits, hotmart):
    """Return campaign-only counts; caller must validate scope and completeness.

    Direct = first checkout_click preceded by page_view but by *no observed*
    exploration event. It does not imply that the person failed to read.
    Hotmart rows were already filtered to approved product and exclusive ad xcod,
    but aggregated event_type counts are not unique paid transactions.
    """
    allowed = {
        visit["visit_id"] for visit in arrived_visits
        if isinstance(visit, dict) and visit.get("visit_id") is not None
    }
    states = {
        visit_id: {
            "arrived": False,
            "version": None,
            "explored": False,
            "app_seen": False,
            "section_seen": False,
            "checkout": None,
            "app_any": False,
        }
        for visit_id in allowed
    }

    for event in events:
        if not isinstance(event, dict):
            continue
        state = states.get(event.get("visit_id"))
        if state is None:
            continue
        event_name = event.get("event")
        if event_name == "page_view":
            if not state["arrived"]:
                state["arrived"] = True
                state["version"] = event.get("landing_version") or "unknown"
            continue
        # Checkout can be observed before page_view on incomplete/inconsistent
        # tracking. Keep this case explicit rather than claiming an early click.
        if event_name == "checkout_click" and state["checkout"] is None:
            if not state["arrived"]:
                state["checkout"] = "unclassified"
            elif state["explored"]:
                state["checkout"] = "after_exploration"
            else:
                state["checkout"] = "without_prior_signal"
            state["app_before_checkout"] = bool(state["app_seen"])
            state["section_before_checkout"] = bool(state["section_seen"])
        if event_name == "app_interest_click":
            state["app_any"] = True
        # Intersections for hero/topo and the first problem statement can fire
        # while the visitor has not scrolled at all. Count only later named sections.
        section_name = str(event.get("slot") or "").strip().lower()
        meaningful_section = (
            event_name == "section_view"
            and bool(section_name)
            and section_name not in FIRST_FOLD_SECTIONS
        )
        if state["arrived"] and (event_name in EXPLORATION_EVENTS or meaningful_section):
            state["explored"] = True
            if event_name == "app_interest_click":
                state["app_seen"] = True
            if meaningful_section:
                state["section_seen"] = True

    by_version = defaultdict(lambda: {
        "visits": 0,
        "app_interest_visits": 0,
        "checkout_visits": 0,
        "after_exploration": 0,
        "without_prior_signal": 0,
        "unclassified": 0,
    })
    counts = {
        "visits": len(allowed),
        "app_interest_visits": 0,
        "checkout_visits": 0,
        "after_exploration": 0,
        "without_prior_signal": 0,
        "unclassified": 0,
        "app_before_checkout": 0,
        "section_before_checkout": 0,
    }
    for state in states.values():
        version = state["version"] or "unknown"
        bucket = by_version[version]
        bucket["visits"] += 1
        if state["app_any"]:
            counts["app_interest_visits"] += 1
            bucket["app_interest_visits"] += 1
        classification = state["checkout"]
        if classification:
            counts["checkout_visits"] += 1
            bucket["checkout_visits"] += 1
            counts[classification] += 1
            bucket[classification] += 1
            counts["app_before_checkout"] += int(state.get("app_before_checkout", False))
            counts["section_before_checkout"] += int(state.get("section_before_checkout", False))

    if (
        counts["after_exploration"] +
        counts["without_prior_signal"] +
        counts["unclassified"] != counts["checkout_visits"]
    ):
        raise RuntimeError("Conversion Radar classification incomplete")

    notifications = 0
    approval_notifications = 0
    for row in hotmart:
        if not isinstance(row, dict):
            continue
        count = row.get("events", 0)
        if type(count) is not int or count < 0:
            raise RuntimeError("Invalid Hotmart aggregated notification count")
        notifications += count
        if str(row.get("event_type") or "").strip().upper() == "PURCHASE_APPROVED":
            approval_notifications += count

    return {
        "schema_version": 1,
        "source": "analytics_events_exact_campaign",
        "counts": counts,
        "by_version": [
            {"landing_version": version, **values}
            for version, values in sorted(by_version.items())
        ],
        "hotmart": {
            "matched_notifications": notifications,
            "approved_notifications": approval_notifications,
            "approved_unique_purchases": None,
            "attribution": "exclusive_campaign_ad_xcod",
            "note": (
                "Notificações de aprovação não equivalem a compras únicas; "
                "deduplicação por transação e validação comercial ainda não comprovadas."
            ),
        },
        "definitions": {
            "without_prior_signal": (
                "Primeiro clique no checkout após page_view, sem outro evento de "
                "exploração observado antes dele; não significa ausência de leitura."
            ),
            "after_exploration": (
                "Primeiro clique no checkout após seção além da dobra inicial, interesse no app, "
                "engajamento ou rolagem observado na mesma visita."
            ),
            "unclassified": (
                "Clique anterior ao page_view na ordem registrada; cronologia insuficiente."
            ),
            "app_interest_visits": (
                "Visitas com app_interest_click observado em qualquer momento, "
                "não necessariamente antes do checkout."
            ),
        },
    }
