import sys
import unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from site_diagnostics import query_campaign_coverage

class Cursor:
    sql=[]
    def __enter__(self):return self
    def __exit__(self,*a):return False
    def execute(self,sql,args=None):
        self.sql.append((sql,args))
        assert 'DELETE' not in sql.upper() and 'UPDATE' not in sql.upper()
    def fetchone(self):
        return {"event_ids":20,"page_views":1,"orphan_exits":19,"checkout_ids":0}
class Conn:
    def __init__(self):self.cursor_inst=Cursor();self.readonly=False;self.closed=False
    def set_session(self,**kwargs):self.readonly=kwargs.get("readonly")
    def cursor(self,**kwargs):return self.cursor_inst
    def commit(self):pass
    def close(self):self.closed=True
class TestPaidCoverage(unittest.TestCase):
    def test_readonly_and_campaign_alias_only(self):
        conn=Conn()
        out=query_campaign_coverage(lambda:conn,datetime.fromisoformat("2026-12-08T00:00:00-03:00"),3,["ads202"])
        self.assertEqual(out["scope"],"selected_campaign")
        self.assertEqual(out["summary"]["orphan_exits"],19)
        self.assertEqual(out["summary"]["page_views"],1)
        self.assertTrue(conn.readonly and conn.closed)
        self.assertEqual(conn.cursor_inst.sql[-1][1][0],["ads202"])
    def test_rejects_broadening_aliases(self):
        with self.assertRaises(ValueError):
            query_campaign_coverage(lambda:None,datetime.fromisoformat("2026-12-08T00:00:00-03:00"),3,[""])
        with self.assertRaises(ValueError):
            query_campaign_coverage(lambda:None,datetime.fromisoformat("2026-12-08T00:00:00-03:00"),3,[])
if __name__=='__main__':unittest.main()
