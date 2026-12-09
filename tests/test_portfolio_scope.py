import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from portfolio_scope import LEONARDO, UPEXFLOW, SCOPES, resolve, cache_scope

class PortfolioScopeTests(unittest.TestCase):
    def test_trade_attribution(self):
        s = resolve(LEONARDO, "1664444068796205", "trade-em-numeros", "ads202")
        self.assertEqual(s.xcodes, ("tn120252891242410548",))
        self.assertEqual(s.hotmart_product_id, 4083679)

    def test_fail_closed(self):
        for args in [(UPEXFLOW, "1664444068796205", "trade-em-numeros", "ads202"), (LEONARDO, "1778865116534003", "trade-em-numeros", "ads202"), (LEONARDO, "1664444068796205", "mapa", "ads202"), ("", "", "", "ads202"), (LEONARDO, "1664444068796205", "trade-em-numeros", "missing")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                resolve(*args)

    def test_no_cross_cache_or_xcod(self):
        self.assertEqual(len({cache_scope(s) for s in SCOPES.values()}), len(SCOPES))
        xs = [x for s in SCOPES.values() for x in s.xcodes]
        self.assertEqual(len(xs), len(set(xs)))
