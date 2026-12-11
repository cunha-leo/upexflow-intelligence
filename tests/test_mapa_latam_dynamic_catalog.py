"""MAPA BR/ES share a portfolio and Meta account, never a Hotmart product."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

from campaign_catalog import (
    PRODUCTS, seed, merge, resolve_dynamic, destination_market, save, load
)
from catalog_scope import report
from portfolio_scope import SCOPES

MAPA = PRODUCTS[0]
ACCOUNT = MAPA["account_id"]
BR = "120253102636340503"
ES = "120253102958080503"
BR_ADS = ("120253103353010503", "120253103343250503")
ES_ADS = ("120253103368230503", "120253103375560503")


def campaign(cid):
    return dict(id=cid, account_id=ACCOUNT,
                name=("MAPA | T05 | LATAM | Ventas Purchase | Clayton + Presentadora"
                      if cid == ES else "MAPA | T05 | BR | LPV"),
                start_time="2026-12-10T17:40:00-0300", effective_status="ACTIVE")


def ad(cid, aid, path):
    return dict(id=aid, campaign_id=cid, account_id=ACCOUNT, name=aid,
                effective_status="ACTIVE", creative={
                    "object_story_spec": {"video_data": {"call_to_action": {
                        "type": "LEARN_MORE",
                        "value": {"link": "https://upexflow.com" + path}
                    }}},
                    "url_tags": ("utm_campaign=mapa_criterio_t05_latam_202612" if cid == ES
                                 else "utm_campaign=mapa_criterio_t05_br_202612")
                })


class MapaLatamCatalogTests(unittest.TestCase):
    def test_t05_seed_has_two_market_boundaries(self):
        rows = {r["id"]: r for r in seed(MAPA)}
        self.assertEqual(rows[BR]["market"], "br")
        self.assertEqual(rows[ES]["market"], "latam")
        self.assertEqual(rows[ES]["product_key"], "mapa")
        self.assertEqual(SCOPES["mapa_criterio_t05_latam_202612"].hotmart_product_id, 9205660)
        self.assertEqual(SCOPES["mapa_criterio_t05_latam_202612"].xcod_prefix, "ml")

    def test_market_is_verified_by_exact_destination(self):
        self.assertEqual(destination_market("https://upexflow.com/mapa/?utm_source=meta", MAPA), "br")
        self.assertEqual(destination_market("https://upexflow.com/mapa-es/", MAPA), "latam")
        self.assertEqual(destination_market("https://upexflow.com/mapa-es", MAPA), "latam")
        for path in ("/mapa-english/", "/mapa-es-falso/", "/mapa-oferta/"):
            self.assertIsNone(destination_market("https://upexflow.com" + path, MAPA))
        self.assertIsNone(destination_market("https://fraud.example/mapa-es/", MAPA))
        self.assertIsNone(destination_market("javascript:alert(1)", MAPA))

    def test_both_t05_campaigns_available_in_one_portfolio(self):
        ads = [ad(BR, k, "/mapa/") for k in BR_ADS] + [ad(ES, k, "/mapa-es/") for k in ES_ADS]
        rows = merge(MAPA, seed(MAPA), [campaign(BR), campaign(ES)], ads)
        by_id = {r["id"]: r for r in rows}
        for key, market, expected_ads in ((BR, "br", BR_ADS), (ES, "latam", ES_ADS)):
            row = by_id[key]
            self.assertEqual(row["product_key"], "mapa")
            self.assertEqual(row["market"], market)
            self.assertEqual(row["association"], "destination_verified")
            self.assertEqual({a["id"] for a in row["ads"]}, set(expected_ads))
        with tempfile.TemporaryDirectory() as root:
            save(MAPA, root, rows, "2026-12-11T01:23:00Z")
            for cid,market in ((BR, "br"), (ES, "latam")):
                prod, row=resolve_dynamic(MAPA["portfolio_id"], ACCOUNT, "mapa", cid, root)
                self.assertEqual(prod["product_key"], "mapa")
                self.assertEqual(row["market"], market)

    def test_cached_unassigned_es_becomes_verified_after_resync(self):
        prior = seed(MAPA)
        prior = [r for r in prior if r["id"] != ES]
        prior.append(dict(id=ES,account_id=ACCOUNT,product_key=None,name="LATAM",start="2026-12-10",
                          status="ACTIVE",ads=[dict(id=i,name=i) for i in ES_ADS],
                          aliases=["mapa_criterio_t05_latam_202612",ES],association="unassigned"))
        result=merge(MAPA,prior,[campaign(ES)],[ad(ES,i,"/mapa-es/") for i in ES_ADS])
        es=next(r for r in result if r["id"]==ES)
        self.assertEqual(es["product_key"],"mapa")
        self.assertEqual(es["market"],"latam")

    def test_mixed_destinations_quarantined(self):
        rows=merge(MAPA,seed(MAPA),[campaign(ES)],
                   [ad(ES,ES_ADS[0],"/mapa-es/"),ad(ES,ES_ADS[1],"/mapa/")])
        es=next(r for r in rows if r["id"]==ES)
        self.assertIsNone(es["product_key"])
        self.assertIsNone(es["market"])

    def test_known_es_redirected_to_br_is_quarantined(self):
        rows=merge(MAPA,seed(MAPA),[campaign(ES)],
                   [ad(ES,i,"/mapa/") for i in ES_ADS])
        es=next(r for r in rows if r["id"]==ES)
        self.assertIsNone(es["product_key"])

    def test_es_and_br_use_separate_commercial_ids_in_dynamic_query(self):
        ads = [ad(BR, k, "/mapa/") for k in BR_ADS] + [ad(ES, k, "/mapa-es/") for k in ES_ADS]
        rows = merge(MAPA, seed(MAPA), [campaign(BR), campaign(ES)], ads)
        with tempfile.TemporaryDirectory() as root:
            save(MAPA, root, rows, "2026-12-11T01:23:00Z")
            with patch("catalog_scope._query_campaign", return_value={"summary": {"visits": 0}}) as query:
                with patch("catalog_scope.catalog_report", return_value={"available": True}):
                    with patch("catalog_scope._db_connect", side_effect=RuntimeError("no real db")):
                        es = report(MAPA["portfolio_id"], ACCOUNT, "mapa", ES, 3, root)
                        self.assertEqual(es["analytics"]["campaign_id"], ES)
                        self.assertEqual(query.call_args.args[4], 9205660)
                        self.assertEqual(set(query.call_args.args[3]), {"ml"+i for i in ES_ADS})
                        br = report(MAPA["portfolio_id"], ACCOUNT, "mapa", BR, 3, root)
                        self.assertEqual(br["analytics"]["campaign_id"], BR)
                        self.assertEqual(query.call_args.args[4], 9097865)
                        self.assertEqual(set(query.call_args.args[3]), {"ma"+i for i in BR_ADS})


if __name__ == "__main__":
    unittest.main()
