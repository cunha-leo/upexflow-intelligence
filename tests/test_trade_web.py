import sys,threading,unittest,json
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
import server
class TradeWebTests(unittest.TestCase):
    def test_web_and_scope(self):
        http=ThreadingHTTPServer(("127.0.0.1",0),server.Server)
        thread=threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        base="http://127.0.0.1:"+str(http.server_address[1])
        try:
            for path in ("/","/trade.html","/trade.js","/healthz"):
                with urlopen(base+path,timeout=3) as response:self.assertEqual(response.status,200)
            with self.assertRaises(HTTPError) as exc:urlopen(base+"/api/trade-scope?portfolio=wrong",timeout=3)
            self.assertEqual(exc.exception.code,400)
            with patch("meta_insights.trade_report",return_value={"available":False}),patch("trade_scope.query",side_effect=RuntimeError):
                with urlopen(base+"/api/trade-scope?portfolio=350666871461151&account=1664444068796205&product=trade-em-numeros&campaign=ads202",timeout=3) as response:
                    d=json.load(response);self.assertIsNone(d["analytics"]);self.assertFalse(d["meta"]["available"])
        finally:
            http.shutdown();http.server_close();thread.join(timeout=3)
