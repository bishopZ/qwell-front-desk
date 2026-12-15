import unittest

from frontdesk import python_problem
from frontdesk.tests.helpers import Harness


class PythonVersion(unittest.TestCase):
    def test_old_python_gets_a_clear_message(self):
        msg = python_problem((3, 9, 18))
        self.assertIn("3.10", msg)
        self.assertIn("3.9", msg)

    def test_current_python_is_fine(self):
        self.assertIsNone(python_problem((3, 10, 0)))


class Counts(unittest.TestCase):
    """AC-11: dashboard counts equal GET /org/activation for the clock date."""

    @classmethod
    def setUpClass(cls):
        cls.h = Harness()

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def check_date(self):
        st = self.h.get("/api/state")
        expected = self.h.mock.activation(as_of=st["clock"]["date"])["counts"]
        self.assertEqual(st["counts"], expected)
        return st

    def test_counts_match_at_start_and_event_day(self):
        st = self.check_date()
        self.assertEqual(st["clock"]["date"], "2026-11-02")
        status, _ = self.h.post("/api/clock/advance", {"to": "event_day"})
        self.assertEqual(status, 200)
        st = self.check_date()
        self.assertEqual(st["clock"]["date"], "2026-12-14")
        # Snapshot day matches the pack's activation_status.csv (14/2/65/1/2).
        snap = self.h.mock.activation(as_of="2026-12-13")["counts"]
        self.assertEqual(snap, {"active": 14, "inactive": 2, "never_activated": 65, "paused": 1, "withdrawn": 2})

    def test_clock_advance_needs_a_target(self):
        status, body = self.h.post("/api/clock/advance", {})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "bad_request")

    def test_page_is_served(self):
        import urllib.request
        html = urllib.request.urlopen(f"http://127.0.0.1:{self.h.app_port}/", timeout=5).read().decode()
        self.assertIn("QWELL volunteer front desk", html)


if __name__ == "__main__":
    unittest.main()
