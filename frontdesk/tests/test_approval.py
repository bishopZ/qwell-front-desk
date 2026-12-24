import unittest

from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import Harness
from frontdesk.tests.test_intake import scripted


class Approval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness(mock_port=8809, app_port=8810, fake_client=FakeClient(reply=scripted))
        cls.h.post("/api/clock/advance", {"to": "event_day"})
        cls.h.post("/api/run", {})

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def outbox(self):
        return self.h.mock.get("/outbox")["items"]

    def pending(self, outcome):
        data = self.h.get("/api/people")
        for sid, p in data["people"].items():
            d = data["drafts"].get(p.get("draft") or "")
            if p["outcome"] == outcome and d and d["status"] == "pending" and not p.get("stuck"):
                return sid, d
        self.fail(f"no pending {outcome} draft")

    def test_1_ac9_nothing_in_outbox_before_approval(self):
        self.assertEqual(self.outbox(), [])

    def test_2_ac9_approve_records_not_sent(self):
        sid, d = self.pending("not_a_fit_right_now")

        def offer(st):   # give it an open task so the assignment path runs too
            st["drafts"][d["id"]]["opp_id"] = "OPP-202"
            st["people"][sid]["outcome"] = "move_forward"
        self.h.app.store.update(offer)
        status, r = self.h.post(f"/api/drafts/{d['id']}/approve", {})
        self.assertEqual(status, 200, r)
        self.assertFalse(r["blocked"])
        items = {i["id"]: i for i in self.outbox()}
        self.assertEqual(items[r["draft"]["outbox_id"]]["status"], "recorded_not_sent")
        self.assertTrue(r["draft"]["assignment_id"].startswith("AS-"))
        self.assertTrue(any(a["person_ref"] == sid and a["opp_id"] == "OPP-202"
                            for a in self.h.mock.get("/org/assignments")))
        board = self.h.get("/api/board")
        col = next(c for c, xs in board["columns"].items() if any(x["person"] == sid for x in xs))
        self.assertEqual(col, "waiting_on_them")

    def test_3_edit_then_approve(self):
        sid, d = self.pending("not_a_fit_right_now")
        status, r = self.h.post(f"/api/drafts/{d['id']}/approve",
                                {"subject": "Thank you from QWELL", "body": "Hi, thank you. We'll keep you in mind."})
        self.assertEqual(status, 200, r)
        self.assertTrue(r["draft"]["edited"])
        self.assertTrue(r["draft"]["required_lines"])
        item = next(i for i in self.outbox() if i["id"] == r["draft"]["outbox_id"])
        self.assertIn("We'll keep you in mind.", item["body"])
        self.assertIn('"stop"', item["body"])

    def test_4_reject_then_handled(self):
        sid, d = self.pending("not_a_fit_right_now")
        status, r = self.h.post(f"/api/drafts/{d['id']}/reject", {"note": "I'll call them"})
        self.assertEqual(r["draft"]["status"], "rejected")
        status, r2 = self.h.post(f"/api/drafts/{d['id']}/approve", {})
        self.assertEqual(status, 400)
        self.assertIn(sid, [i["person"] for i in self.h.get("/api/board")["needs_you"]])
        self.h.post(f"/api/people/{sid}/handled", {"note": "called"})
        self.assertNotIn(sid, [i["person"] for i in self.h.get("/api/board")["needs_you"] if i["job"] == "Intake"])

    def test_5_outbox_refusal_blocks_the_draft(self):
        # Alex paused fundraising appeals on Dec 8; a draft with that purpose must be refused.
        def plant(st):
            st["people"]["SU-ALEX"]["draft"] = "DR-9999"
            st["drafts"]["DR-9999"] = {"id": "DR-9999", "person": "SU-ALEX", "job": "intake", "kind": "test",
                                       "purpose": "fundraising_appeals", "channel": "email", "subject": "Year-end",
                                       'body': 'From QWELL. Reply "stop" to opt out.', "status": "pending",
                                       "edited": False}
        self.h.app.store.update(plant)
        status, r = self.h.post("/api/drafts/DR-9999/approve", {})
        self.assertEqual(status, 200, r)
        self.assertTrue(r["blocked"])
        self.assertEqual(r["draft"]["status"], "blocked")
        self.assertIn("paused", r["draft"]["block_reason"])
        self.assertIn("SU-ALEX", [i["person"] for i in self.h.get("/api/board")["needs_you"]])

    def test_6_ac21_columns_and_needs_you_count(self):
        board = self.h.get("/api/board")
        seen = [x["person"] for xs in board["columns"].values() for x in xs]
        signups = self.h.mock.get("/org/signups")
        self.assertEqual(sorted(seen), sorted(s["signup_id"] for s in signups))   # each exactly once
        data = self.h.get("/api/people")
        expected = sum(1 for d in data["drafts"].values() if d.get("job") == "intake"
                       and d["status"] in ("pending", "blocked", "rejected")
                       and not data["people"][d["person"]].get("handled"))
        expected += sum(1 for d in data["drafts"].values()
                        if d.get("job") == "onboarding" and d["status"] in ("pending", "blocked"))
        expected += sum(1 for p in data["people"].values()
                        if p["outcome"] == "needs_a_person" and not p.get("draft") and not p.get("handled"))
        stuck = [p for p in data["people"].values()   # onboarding: stuck, not yet taken by a person
                 if p.get("stuck") and p.get("stuck_ack") != p["stuck"]["key"]]
        ours = [p for p in stuck if p.get("onboarding_by_front_desk") or p["outcome"] == "on_roster"]
        expected += len(ours) + (1 if len(stuck) > len(ours) else 0)   # one summary card for the rest (OQ-BD1)
        st = self.h.app.store.load()
        expected += sum(1 for r in st.get("inbox", {}).values() if r.get("needs_person") and not r.get("handled"))
        self.assertEqual(len(board["needs_you"]), expected)
        self.assertEqual(board["header"]["needs_you"], expected)
        self.assertFalse(board["mock_restarted"])

    def test_7_demo_reset_clears_both_sides(self):
        status, r = self.h.post("/api/demo/reset", {})
        self.assertEqual(status, 200)
        self.assertEqual(self.h.get("/api/people")["drafts"], {})
        self.assertEqual(self.outbox(), [])
        self.assertTrue(r["clock"].startswith("2026-11-02"))


if __name__ == "__main__":
    unittest.main()
