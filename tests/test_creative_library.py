import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from creative_library import _url,preview_url,_creative,_ad
class CreativeTests(unittest.TestCase):
    def test_reject_untrusted_urls(self):
        self.assertIsNone(_url("https://fbcdn.net.evil.test/x.jpg"))
        self.assertIsNone(_url("http://x.fbcdn.net/x.jpg"))
        self.assertIsNone(_url("https://x.fbcdn.net/x.jpg?access_token=secret"))
        self.assertIsNone(preview_url({"data":[{"body":'<iframe src="https://evil.test/ads/api/preview_iframe.php"></iframe>'}]}))
    def test_parse_preview_only(self):
        u="https://business.facebook.com/ads/api/preview_iframe.php?d=fixture"
        self.assertEqual(preview_url({"data":[{"body":'<iframe src="'+u+'"></iframe><script>bad()</script>'}]}),u)
    def test_do_not_infer_video(self):
        r,_=_creative("12","Sofia",{"id":"12","creative":{"id":"34","object_type":"SHARE"}})
        self.assertIsNone(r["format"])
    def test_campaign_isolation(self):
        with self.assertRaises(ValueError):_ad("mapa_criterio_t03_202612","120252960922250503")
