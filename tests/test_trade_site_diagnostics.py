import sys
import unittest
from pathlib import Path
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from site_diagnostics import query

class FakeCursor:
    def __init__(self):
        self.sql=[]
        self.reads=0
    def __enter__(self):
        return self
    def __exit__(self,*a):
        return False
    def execute(self,sql,params=None):
        self.sql.append((sql,params))
        if "DELETE " in sql.upper() or "INSERT " in sql.upper() or "UPDATE " in sql.upper():
            raise AssertionError("read only")
    def fetchone(self):
        return {"visits":8,"offer_click":1,"fixed_offer_click":1,"checkout_click":2,"avg_scroll":27.9,"max_scroll":100,"fixed_reached_50":1}
    def fetchall(self):
        return [{"time_brt":"09/12 14:47","channel":"direct","max_scroll":73,"fixed_offer_click":1,"offer_click":1,"checkout_click":1}]
class FakeConn:
    def __init__(self):
        self.cursor_ref=FakeCursor()
        self.closed=False
        self.readonly=False
    def set_session(self,**args):
        self.readonly=args.get("readonly")
    def cursor(self,**args):
        return self.cursor_ref
    def commit(self): pass
    def close(self): self.closed=True

class DiagnosticsTests(unittest.TestCase):
    def test_separate_unattributed_visits_without_writes(self):
        conn=FakeConn()
        x=query(lambda:conn, datetime.fromisoformat("2026-12-08T00:00:00-03:00"),3)
        self.assertTrue(x["available"])
        self.assertEqual(x["scope"],"unattributed_site_only")
        self.assertEqual(x["summary"]["fixed_offer_click"],1)
        self.assertEqual(x["summary"]["checkout_click"],2)
        self.assertEqual(x["recent"][0]["max_scroll"],73)
        self.assertTrue(conn.readonly and conn.closed)
        self.assertTrue(all("campaign = ''" in sql for sql,_ in conn.cursor_ref.sql[1:]))
        self.assertTrue(all("page_view" in sql for sql,_ in conn.cursor_ref.sql[1:]))
    def test_reject_invalid_window_before_db(self):
        with self.assertRaises(ValueError): query(lambda:None,datetime.fromisoformat("2026-12-08T00:00:00-03:00"),30)
if __name__=="__main__":unittest.main()
