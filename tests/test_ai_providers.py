import sys,unittest,tempfile,os,json
from pathlib import Path
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
import ai_providers as a
class Fixture(BytesIO):
    pass
def fake(req,timeout=0):
    if req.full_url.endswith("/models"):return Fixture(json.dumps({"data":[{"id":"gpt-5-mini"},{"id":"gpt-audio-mini"},{"id":"gpt-5-nano"}]}).encode())
    return Fixture(json.dumps({"output":[{"content":[{"type":"output_text","text":"Synthetic answer"}]}],"usage":{"input_tokens":10,"output_tokens":5}}).encode())
class ProviderTests(unittest.TestCase):
    def setUp(self):
        a.CACHE.clear();a.LAST_GENERATION=0
    def test_vault_and_catalog(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertTrue(a.vault_ready(root))
            self.assertEqual(a.save_key("openai","fixture-not-a-secret",root,fake)["state"],"saved")
            self.assertEqual(a.catalog("openai",root,fake)["models"],["gpt-5-mini","gpt-5-nano"])
            self.assertNotIn("fixture",json.dumps(a.status(root)))
            self.assertEqual(os.stat(Path(root)/"openai.key").st_mode&0o777,0o600)
            ctx={"product_key":"mapa","mode":"page","scope":{"campaign":"mapa_criterio_t03_202612"}}
            d=a.ask({"provider":"openai","model":"gpt-5-mini","question":"Test","context":ctx,"consent":True},root,fake)
            self.assertEqual(d["answer"],"Synthetic answer")
            with self.assertRaises(ValueError):a.ask({"provider":"openai","model":"gpt-5-mini","question":"Test","context":ctx},root,fake)
    def test_bad_scope_and_vault(self):
        with tempfile.TemporaryDirectory() as root:
            os.chmod(root,0o755);self.assertFalse(a.vault_ready(root))
            self.assertEqual(a.save_key("openai","fixture-not-a-secret",root,fake)["state"],"vault_unavailable")
            with self.assertRaises(ValueError):a.catalog("../not-provider",root,fake)
