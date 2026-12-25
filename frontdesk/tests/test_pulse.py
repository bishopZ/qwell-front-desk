"""Task 10: the Pulse tab (FR-17 to FR-20). Totals from the store, measures from the data."""
import json
import unittest

from frontdesk.jobs import pulse
from frontdesk.store import empty
from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import REPO, Harness
from frontdesk.tests.test_gifts import NOTICE
from frontdesk.tests.test_intake import scripted

BASELINE = REPO / "data/org-ops/volunteer-journey/baseline.json"


def measures():
    return {m["measure"]: m["value_in_this_data"] for m in json.loads(BASELINE.read_text())["january_measures"]}


class Counting(unittest.TestCase):
    """A small store with known answers, so a wrong rule can't hide behind a matching total."""

    def setUp(self):
        s = self.s = empty()
        s["drafts"] = {
            "1": {"job": "intake", "person": "A", "status": "approved", "edited": True, "created_at": "2026-12-01T09",
                  "approved_at": "2026-12-10T09"},
            "2": {"job": "intake", "person": "B", "status": "approved", "edited": False, "created_at": "2026-12-01T09",
                  "approved_at": "2026-12-02T09"},
            "3": {"job": "onboarding", "person": "A", "status": "rejected", "edited": False, "created_at": "2026-12-09T09",
                  "rejected_at": "2026-12-10T09"},
            "4": {"job": "onboarding", "person": "B", "status": "withdrawn", "edited": False, "created_at": "2026-12-09T09"},
            "5": {"job": "intake", "person": "C", "status": "blocked", "edited": True, "created_at": "2026-12-01T09"}}
        s["runs"] = [{"at": "2026-12-01T09", "job": "intake", "input_tokens": 100, "output_tokens": 10, "cost_usd": 0.02},
                     {"at": "2026-12-10T09", "job": "intake", "input_tokens": 200, "output_tokens": 20, "cost_usd": 0.04}]

    def test_all_time(self):
        t = pulse.work(self.s)["total"]
        self.assertEqual([t[k] for k in pulse.COUNTS], [5, 1, 2, 1, 1, 1, 1])
        self.assertEqual([t[k] for k in pulse.RUNS], [2, 300, 30, 0.06])
        self.assertEqual(t["unedited_share"], 0.5)

    def test_a_week_counts_each_thing_on_its_own_day(self):
        t = pulse.work(self.s, "2026-12-08", "2026-12-14")["total"]
        self.assertEqual([t[k] for k in pulse.COUNTS], [2, 1, 1, 1, 0, 1, 0])
        self.assertEqual(t["calls"], 1)
        self.assertEqual(t["unedited_share"], 0.0)

    def test_no_approvals_is_no_rate_not_zero(self):
        self.assertIsNone(pulse.work(empty())["total"]["unedited_share"])

    def test_promises(self):
        self.s["promises"] = {"a": {"due": "2026-12-10", "kept": "2026-12-09"}, "b": {"due": "2026-12-13", "kept": None},
                              "c": {"due": "2026-12-14", "kept": None}, "d": {"due": None, "kept": None},
                              "e": {"due": "2026-11-10", "kept": "2026-11-09"}}
        self.assertEqual(pulse.promises(self.s, "2026-12-14", "2026-12-08", "2026-12-14"),
                         {"made": 5, "kept": 2, "overdue": 1, "open": 2, "kept_this_week": 1})

    def test_monthly_estimate(self):
        m = pulse.monthly_estimate(pulse.work(self.s), {"signups": 40, "gifts": 60})
        self.assertEqual(m["cost_usd"], 1.2)   # 0.03 a call, 40 signups
        self.assertFalse(m["complete"])        # gifts have no calls to measure from

    def test_first_replies(self):
        self.s["people"] = {"A": {"outcome": "move_forward"}, "A2": {"outcome": "duplicate", "duplicate_of": "A"},
                            "B": {"outcome": "not_a_fit_right_now"}, "C": {"outcome": "move_forward"},
                            "D": {"outcome": "on_roster"}}
        signups = [{"signup_id": k, "submitted_at": f"{day}T10"} for k, day in
                   (("A", "2026-12-01"), ("A2", "2026-12-08"), ("B", "2026-12-01"), ("C", "2026-12-01"),
                    ("D", "2026-12-01"), ("E", "2026-12-14"))]
        self.assertEqual(pulse.first_replies(self.s, signups),
                         {"n": 3, "of": 6, "share": 0.5, "within_2_days": 2, "no_reply_due": 1})


class AtEventDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness(mock_port=8835, app_port=8836, fake_client=FakeClient(reply=scripted))
        cls.h.post("/api/clock/advance", {"to": "event_day"})
        cls.before = cls.h.get("/api/pulse")
        status, r = cls.h.post("/api/run", {})
        assert status == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def check_january(self, j):
        want = measures()
        a = want["Share completing a first task within seven days"]
        self.assertEqual(j["first_task_7_days"], {"n": a["numerator"], "of": a["denominator"], "share": a["share"]})
        b = want["Repeat contributions"]
        self.assertEqual(j["repeat"], {"n": b["numerator"], "of": b["denominator"], "share": b["share"]})
        c = want["Unassigned signups"]
        self.assertEqual(j["unassigned"], {"n": c["count"], "of": c["of_signups"]})
        e = want["How often the lead had to intervene"]
        self.assertEqual(j["lead_touches"], {"n": e["lead_touches"], "people": e["people"], "per_person": e["per_person"]})
        self.assertEqual(j["first_reply_median_days"], want["Time to first useful action"]["median_days"])

    def test_january_measures_equal_the_baseline(self):
        self.assertEqual(self.before["january"]["as_of"], json.loads(BASELINE.read_text())["as_of"])
        self.check_january(self.before["january"])            # before the front desk has read anyone
        self.check_january(self.h.get("/api/pulse")["january"])   # and after a Run

    def test_z_totals_equal_the_store_after_approvals_edits_and_a_rejection(self):
        pending = [d for d in self.h.get("/api/people")["drafts"].values()
                   if d["job"] == "intake" and d["status"] == "pending"]
        same, edited, no = pending[:3]
        # The page always posts the subject and body, changed or not.
        self.h.post(f"/api/drafts/{same['id']}/approve", {"subject": same["subject"], "body": same["body"]})
        self.h.post(f"/api/drafts/{edited['id']}/approve", {"subject": edited["subject"], "body": "Hello.\n" + edited["body"]})
        self.h.post(f"/api/drafts/{no['id']}/reject", {})
        self.h.post("/api/gifts", {"text": NOTICE})
        _, g = self.h.post("/api/gifts/DEMO-017/approve", {})
        ty = g["thank_you"]
        self.h.post("/api/gifts/DEMO-017/thank-you", {"subject": ty["subject"], "body": ty["body"], "approve": True})

        st, p = self.h.app.store.load(), self.h.get("/api/pulse")
        t, jobs = p["all"]["total"], {r["job"]: r for r in p["all"]["rows"]}
        drafts = list(st["drafts"].values())
        self.assertEqual(t["made"], len(drafts) + 1)   # and the thank-you
        self.assertEqual(jobs["intake"]["made"], sum(1 for d in drafts if d["job"] == "intake"))
        self.assertEqual(jobs["onboarding"]["made"], sum(1 for d in drafts if d["job"] == "onboarding"))
        self.assertEqual(t["made"], t["waiting"] + t["approved"] + t["rejected"] + t["withdrawn"])
        self.assertEqual((t["approved"], t["edited"], t["unedited"], t["rejected"]), (3, 1, 2, 1))
        self.assertEqual((jobs["gifts"]["approved"], jobs["gifts"]["edited"]), (1, 0))
        self.assertEqual(t["unedited_share"], 0.667)
        self.assertEqual(t["calls"], len(st["runs"]))
        self.assertEqual(t["input_tokens"], sum(r["input_tokens"] for r in st["runs"]))
        self.assertEqual(t["output_tokens"], sum(r["output_tokens"] for r in st["runs"]))
        self.assertAlmostEqual(t["cost_usd"], sum(r["cost_usd"] for r in st["runs"]), places=5)
        self.assertEqual(p["promises"]["made"], len(st["promises"]))
        self.assertEqual(p["week"]["total"], t)   # it all happened today
        self.assertGreaterEqual(p["first_replies"]["n"], 2)
        # A change saved after approval is not an edit before approval.
        _, g = self.h.post("/api/gifts/DEMO-017/thank-you", {"subject": "Thanks", "body": ty["body"], "approve": True})
        self.assertFalse(g["thank_you"].get("edited"))


class BeforeTheSnapshot(unittest.TestCase):
    def test_an_early_clock_has_no_lead_touches_and_no_errors(self):
        h = Harness(mock_port=8837, app_port=8838, fake_client=FakeClient(reply=scripted))
        try:
            p = h.get("/api/pulse")
            self.assertIsNone(p["january"]["lead_touches"])
            self.assertIsNone(p["monthly"]["cost_usd"])
        finally:
            h.close()


if __name__ == "__main__":
    unittest.main()
