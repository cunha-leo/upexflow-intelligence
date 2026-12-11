"""Production parity: Trade current runtime + MAPA T05, without attribution leakage."""
import sys
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import campaign_scope
import trade_product_overview
from meta_insights import CAMPAIGNS


class RecordingCursor:
    def __init__(self):
        self.statements = []
        self.single_reads = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        self.statements.append((str(sql), params))

    def fetchone(self):
        self.single_reads += 1
        return {"visits": 1} if self.single_reads == 1 else {"approved_transactions": 1}

    def fetchall(self):
        return []


class RecordingConn:
    def __init__(self):
        self.cursor_object = RecordingCursor()
        self.readonly = False
        self.closed = False
        self.committed = False

    def set_session(self, **kw):
        self.readonly = kw.get("readonly", False)

    def cursor(self, **kw):
        return self.cursor_object

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

    def close(self):
        self.closed = True


class StopAfterSQL(Exception):
    pass


class SQLCheckCursor(RecordingCursor):
    def execute(self, sql, params=None):
        self.statements.append((str(sql), params))
        if "FROM public.analytics_events" in str(sql):
            raise StopAfterSQL()


class ReconciliationTests(unittest.TestCase):
    def test_hotmart_trade_uses_three_commercial_product_ids(self):
        conn = RecordingConn()
        scope = datetime.fromisoformat("2026-12-10T17:40:00-03:00")
        calls = []

        def fake_query(campaign, since, days, xcodes, product_id, connect):
            calls.append((campaign, tuple(xcodes), product_id))
            return {
                "campaign": campaign,
                "summary": {"visits": 1},
                "visit_events": [{"visit_id": "private"}],
                "recent_visits": [{"visit_id": "private", "max_scroll": 50}],
                "complete_aggregates": True,
            }

        with patch.object(trade_product_overview, "_query_campaign", side_effect=fake_query):
            result = trade_product_overview.query(lambda: conn, scope, 3)

        product_reads = [params[0] for sql, params in conn.cursor_object.statements
                         if "FROM public.analytics_hotmart_events" in sql]
        self.assertEqual(product_reads, [[4083679, 9217099, 9217282]])
        self.assertEqual([x[0] for x in calls], ["__trade_all__", "tn_vitrine", ""])
        self.assertTrue(all(x[1] == () and x[2] == 4083679 for x in calls))
        self.assertTrue(result["independent_of_paid_campaign"])
        self.assertEqual(result["all_analytics"]["source_scope"], "trade_product_all_measured")
        self.assertEqual(result["organic_analytics"]["source_scope"], "organic_vitrine_only")
        self.assertEqual(result["direct_analytics"]["source_scope"], "unattributed_site_only")
        for key in ("all_analytics", "organic_analytics", "direct_analytics"):
            self.assertNotIn("visit_events", result[key])
            self.assertNotIn("visit_id", result[key]["recent_visits"][0])
        self.assertTrue(conn.readonly and conn.committed and conn.closed)

    def test_product_wide_trade_query_cannot_apply_to_mapa(self):
        scope = datetime.fromisoformat("2026-12-10T17:40:00-03:00")
        for product_id, should_be_wide in ((4083679, True), (9097865, False), (9205660, False)):
            connection = RecordingConn()
            connection.cursor_object = SQLCheckCursor()
            with self.assertRaises(StopAfterSQL):
                campaign_scope._query_campaign("__trade_all__", scope, 3, [], product_id,
                                               lambda: connection)
            queries = [(sql, params) for sql, params in connection.cursor_object.statements
                       if "FROM public.analytics_events" in sql]
            self.assertEqual(len(queries), 1)
            sql, params = queries[0]
            if should_be_wide:
                self.assertIn("WHERE TRUE", sql)
                self.assertEqual(params, (scope, 3))
            else:
                self.assertIn("WHERE campaign = %s", sql)
                self.assertEqual(params, ("__trade_all__", scope, 3))
            self.assertTrue(connection.closed)

    def test_frontend_preserves_current_commercial_modes(self):
        html = (ROOT / "dashboard" / "trade.html").read_text(encoding="utf-8")
        js = (ROOT / "dashboard" / "trade.js").read_text(encoding="utf-8")
        for mode in ("all", "campaign", "organic", "unattributed"):
            self.assertIn(f'value="{mode}"', html)
        for key in ("commerce-funnel", "all_analytics", "organic_analytics",
                    "direct_analytics", "conversion-mode-note"):
            self.assertIn(key, js if key != "conversion-mode-note" else html)
        self.assertIn('value="mapa_criterio_t05_latam_202612"',
                      (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))

    def test_mapa_remains_separate_and_uses_unique_offer_codes(self):
        self.assertEqual(CAMPAIGNS["mapa_criterio_t05_br_202612"][0], "120253102636340503")
        self.assertEqual(CAMPAIGNS["mapa_criterio_t05_latam_202612"][0], "120253102958080503")
        self.assertEqual(set(campaign_scope.CAMPAIGN_ADS["mapa_criterio_t05_br_202612"]),
                         {"120253103353010503", "120253103343250503"})
        self.assertEqual(set(campaign_scope.CAMPAIGN_ADS["mapa_criterio_t05_latam_202612"]),
                         {"120253103368230503", "120253103375560503"})


if __name__ == "__main__":
    unittest.main()
