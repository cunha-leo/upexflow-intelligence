from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "integrations/analytics-central/trade-proxy/index.html").read_text(encoding="utf-8")
TRACKER = (ROOT / "integrations/analytics-central/trade-proxy/trade-analytics.js").read_text(encoding="utf-8")

class TradeChristmasStaticTest(unittest.TestCase):
    def test_brand_and_real_images_preserved(self):
        self.assertIn("--mint:#35b8a9", HTML)
        self.assertEqual(HTML.count("data:image/png;base64,"), 2)
        self.assertIn("Dados fictícios, sem promessa de desempenho", HTML)

    def test_checkout_and_attribution_identifiers_preserved(self):
        for marker in ('id="buy"', 'data-trade-cta="hero"', 'data-trade-cta="conteudo"', 'data-trade-cta="barra_fixa"', 'trade-analytics.js', 'tn_metrics_v3', '1691842322739274', '4083679', 'X92760168T'):
            with self.subTest(marker=marker):
                self.assertIn(marker, HTML)
        self.assertIn("checkoutURL", TRACKER)
        self.assertIn("xcod", TRACKER)
        self.assertIn("utm_campaign", TRACKER)
        self.assertIn("ad_id", TRACKER)
        self.assertIn("/__analytics", TRACKER)

    def test_no_fake_countdown_in_landing(self):
        self.assertIn("promotionEnd:null", HTML)

    def test_christmas_presentation(self):
        self.assertIn('id="trade-xmas-2026-v1"', HTML)
        self.assertIn("R$ 19,90", HTML)
        self.assertIn("Garantia de 7 dias", HTML)

if __name__ == "__main__":
    unittest.main()
