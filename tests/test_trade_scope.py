import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
import trade_scope
from portfolio_scope import LEONARDO,UPEXFLOW

class TradeQueryTests(unittest.TestCase):
    def test_correct_product_and_xcod(self):
        with patch.object(trade_scope,"_query_campaign",return_value={"summary":{}}) as q:
            r=trade_scope.query(LEONARDO,"1664444068796205","trade-em-numeros","ads202","2026-12-08T00:00:00-03:00",3)
            self.assertEqual(q.call_args.args[3],["tn120252891242410548"])
            self.assertEqual(q.call_args.args[4],4083679)
            self.assertEqual(r["portfolio_id"],LEONARDO)
    def test_cross_portfolio_rejected_before_database(self):
        with patch.object(trade_scope,"_query_campaign") as q:
            with self.assertRaises(ValueError):
                trade_scope.query(UPEXFLOW,"1664444068796205","trade-em-numeros","ads202","2026-12-08T00:00:00-03:00",3)
            q.assert_not_called()
