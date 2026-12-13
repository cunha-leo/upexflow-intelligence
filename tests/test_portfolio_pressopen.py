"""Portfolio → Product → Campaign isolation tests for Intelligence / PressOpen.

No Meta network, no production database and no personal data needed.
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "dashboard"))

from campaign_catalog import PRODUCTS, portfolio_products, destination_market, path_for, seed
from portfolio_scope import LEONARDO, UPEXFLOW, resolve
from pressopen_t03 import CAMPAIGNS, origin_creative, journeys, commerce


def product(key):
    return next(p for p in PRODUCTS if p["product_key"] == key)


class PortfolioIsolation(unittest.TestCase):
    def test_portfolios_are_distinct(self):
        leo = portfolio_products(LEONARDO)
        self.assertEqual(leo["portfolio_name"], "Leonardo Cunha")
        self.assertEqual({p["product_key"] for p in leo["products"]},
                         {"trade-em-numeros", "travessas-que-encantam"})
        self.assertEqual(leo["shared_pixel"]["pixel_id"], "1691842322739274")
        self.assertNotIn("shared_pixel", leo["products"][0])
        upex = portfolio_products(UPEXFLOW)
        self.assertEqual(upex["portfolio_name"], "UpexFlow")
        self.assertEqual([p["product_key"] for p in upex["products"]], ["mapa"])
        self.assertIsNone(upex["shared_pixel"])

    def test_meta_account_is_shared_but_hotmart_products_are_not(self):
        trade, travessas = product("trade-em-numeros"), product("travessas-que-encantam")
        self.assertEqual(trade["account_id"], travessas["account_id"])
        self.assertEqual(trade["prefix"], travessas["prefix"])
        self.assertNotEqual(trade["hotmart_product_id"], travessas["hotmart_product_id"])
        self.assertNotEqual(trade["product_key"], travessas["product_key"])

    def test_cache_paths_are_isolated_without_breaking_trade(self):
        base = Path("/tmp/intelligence-tests")
        p1 = path_for(product("trade-em-numeros"), base)
        p2 = path_for(product("travessas-que-encantam"), base)
        self.assertNotEqual(p1, p2)
        self.assertEqual(p1.name, "catalog-1664444068796205.json")
        self.assertIn("travessas-que-encantam", p2.name)

    def test_product_scoped_seed_contains_only_its_own_campaigns(self):
        trade = seed(product("trade-em-numeros"))
        pressopen = seed(product("travessas-que-encantam"))
        self.assertTrue(trade)
        self.assertEqual({r["id"] for r in pressopen},
                         {"120252955674340548", "120252974321800548"})
        self.assertTrue(all(r["product_key"] == "travessas-que-encantam" for r in pressopen))
        self.assertTrue(all(r["product_key"] == "trade-em-numeros" for r in trade))
        self.assertTrue(any("T03" in r["name"] for r in pressopen))

    def test_destination_is_not_cross_product(self):
        page = "https://pressopen.digital/travessas/?utm_campaign=pressopen_travessas_t03"
        self.assertEqual(destination_market(page, product("travessas-que-encantam")), "br")
        self.assertIsNone(destination_market(page, product("trade-em-numeros")))
        self.assertIsNone(destination_market("https://trade.pressopen.digital/", product("travessas-que-encantam")))

    def test_cross_product_registry_rejected(self):
        self.assertEqual(resolve(LEONARDO, "1664444068796205",
                                 "travessas-que-encantam", "pressopen_travessas_t03").hotmart_product_id, 9229361)
        with self.assertRaises(ValueError):
            resolve(LEONARDO, "1664444068796205",
                    "trade-em-numeros", "pressopen_travessas_t03")

    def test_t01_t03_origins_are_disjoint(self):
        self.assertEqual(origin_creative({"origin_src":"pressopen_travessas_t03",
                                         "origin_sck":"pressopen_travessas_t03__c_escolha",
                                         "xcod":"pt03c"}, CAMPAIGNS["t03"]), "c_escolha")
        self.assertIsNone(origin_creative({"origin_src":"pressopen_travessas_t01",
                                          "origin_sck":"pressopen_travessas_t01__a_emocional",
                                          "xcod":"pt01a"}, CAMPAIGNS["t03"]))
        self.assertIsNone(origin_creative({"origin_src":"pressopen_travessas_t03",
                                          "origin_sck":"pressopen_travessas_t03__c_escolha",
                                          "xcod":"pt03d"}, CAMPAIGNS["t03"]))

    def test_journey_uses_visit_not_event_totals(self):
        c=CAMPAIGNS["t03"]
        rows=[dict(visit_id="id-1",creative="c_escolha",event=e,scroll_percent=0)
              for e in ("page_view","scroll_25","scroll_50","checkout_click","checkout_click")]
        rows.append(dict(visit_id="id-2",creative="d_valor",event="scroll_75",scroll_percent=75))
        report=journeys(rows,c)
        self.assertEqual(report["c_escolha"]["visits"],1)
        self.assertEqual(report["c_escolha"]["checkout_click"],1)
        self.assertEqual(report["c_escolha"]["scroll_50"],1)
        self.assertEqual(report["d_valor"]["visits"],0)
        self.assertEqual(report["d_valor"]["events_without_page_view"],1)

    def test_bump_without_own_origin_is_not_attributed(self):
        c=CAMPAIGNS["t03"]
        when=datetime.fromisoformat("2026-12-14T14:00:00-03:00")
        rows=[
          dict(product_id=9229361,transaction_hash="hash-a",event_type="PURCHASE_APPROVED",
               occurred_at=when,received_at=when,origin_src=c["utm"],
               origin_sck=c["utm"]+"__d_valor",xcod="pt03d"),
          dict(product_id=9229513,transaction_hash="hash-b",event_type="PURCHASE_APPROVED",
               occurred_at=when,received_at=when,origin_src="",origin_sck="",xcod=""),
        ]
        report=commerce(rows,c)
        self.assertEqual(report["d_valor"]["approved_products"],1)
        self.assertEqual(report["d_valor"]["approved_bumps"],0)
        self.assertIsNone(report["d_valor"]["gross_brl_observed"])

    def test_ui_is_portfolio_first(self):
        page=(BASE/"dashboard"/"trade.html").read_text(encoding="utf-8")
        script=(BASE/"dashboard"/"trade.js").read_text(encoding="utf-8")
        self.assertIn("Portfólio Leonardo Cunha",page)
        self.assertIn('id="product-context"',page)
        self.assertIn('id="portfolio-meta"',page)
        self.assertNotIn("<title>Intelligence · Trade em Números</title>",page)
        self.assertIn("/api/portfolio-products?",script)
        self.assertIn("travessas-que-encantam",script)


if __name__ == "__main__":
    unittest.main()
