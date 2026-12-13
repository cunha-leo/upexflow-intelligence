"""HUB07: diagnostics module is staged inside Intelligence, not a new service."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from diagnostics_dashboard import query_summary, _connect


class FakeCursor:
    def __init__(self):
        self.position = 0
        self.sql = []
    def __enter__(self):
        return self
    def __exit__(self, *_):
        return False
    def execute(self, sql, params=None):
        self.sql.append((sql, params))
    def fetchone(self):
        self.position += 1
        if self.position == 1:
            return {"total": 3}
        if self.position == 2:
            return {"analyzed": 2, "pdfs": 2, "emailed": 1,
                    "desk": 1, "booked": 0, "demos": 0}
        return {"pending": 2}
    def fetchall(self):
        return []


class FakeConnection:
    def __init__(self):
        self.cursor_object = FakeCursor()
        self.closed = False
        self.readonly = False
    def set_session(self, *, readonly, autocommit):
        self.readonly = readonly
        assert autocommit is False
    def cursor(self, *, cursor_factory):
        return self.cursor_object
    def commit(self):
        pass
    def close(self):
        self.closed = True


class DiagnosticsModuleTest(unittest.TestCase):
    def test_module_appears_in_same_sidebar_and_trade_link(self):
        html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf8")
        trade = (ROOT / "dashboard" / "trade.html").read_text(encoding="utf8")
        workspace = (ROOT / "dashboard" / "workspace.js").read_text(encoding="utf8")
        self.assertIn('href="#diagnostics"', html)
        self.assertIn('id="diagnostics" data-module="diagnostics"', html)
        self.assertIn("Central de Diagnósticos", html)
        self.assertIn('href="/#diagnostics"', trade)
        self.assertIn('diagnostics:"Diagnósticos"', workspace)

    def test_unconfigured_source_cannot_fall_back_to_campaign_database(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "not configured"):
                _connect()

    def test_summary_is_readonly_and_tracks_actual_states(self):
        db = FakeConnection()
        result = query_summary(30, connect=lambda: db)
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["totals"]["emailed"], 1)
        self.assertEqual(result["totals"]["pending"], 2)
        self.assertTrue(db.readonly)
        self.assertTrue(db.closed)
        statements = db.cursor_object.sql
        self.assertEqual(len(statements), 5)
        for sql, args in statements[1:]:
            self.assertIn("upex_diagnostics.", sql)
            self.assertEqual(args, (30,))

    def test_invalid_window_is_rejected(self):
        for window in (0, 1, 3, 14, 365, True, None):
            with self.assertRaises(ValueError):
                query_summary(window, connect=lambda: None)


if __name__ == "__main__":
    unittest.main()
