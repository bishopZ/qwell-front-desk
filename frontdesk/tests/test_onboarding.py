"""Task 7: onboarding steps, Stuck and promises (FR-12, FR-20, AC-17, AC-22)."""
import unittest

from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import Harness
from frontdesk.tests.test_intake import scripted


def at(day):
    return f"{day}T09:00:00-06:00"


class SU0045AtEventDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness(mock_port=8811, app_port=8812, fake_client=FakeClient(reply=scripted))
        cls.h.post("/api/clock/advance", {"to": "event_day"})
        status, cls.result = cls.h.post("/api/run", {})
        assert status == 200, cls.result
        cls.board = cls.h.get("/api/board")

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def test_ac17_su0045_flagged_for_the_missed_invite(self):
        p = self.h.get("/api/people")["people"]["SU-0045"]
        self.assertEqual(p["stuck"]["step"], "workspace_invite")
        self.assertIn("workspace invite", p["stuck"]["note"])
        self.assertIn("SU-0045", [x["person"] for x in self.board["columns"]["stuck"]])
        card = next(i for i in self.board["needs_you"] if i["kind"] == "stuck_summary")
        item = next(i for i in card["people"] if i["person"] == "SU-0045")
        self.assertIn("CTO", item["reason"])
        self.assertIn("workspace_invite", [x["step"] for x in card["by_step"]])

    def test_stuck_cards_only_for_people_the_front_desk_onboards(self):   # OQ-BD1
        b = self.h.get("/api/board")
        people = self.h.get("/api/people")["people"]
        for i in b["needs_you"]:
            if i["kind"] == "stuck":
                p = people[i["person"]]
                self.assertTrue(p.get("onboarding_by_front_desk") or p["outcome"] == "on_roster", i["person"])
        cards = [i for i in b["needs_you"] if i["kind"] == "stuck_summary"]
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["count"], len(cards[0]["people"]))
        self.assertEqual(cards[0]["count"], sum(x["count"] for x in cards[0]["by_step"]))
        single = [i["person"] for i in b["needs_you"] if i["kind"] == "stuck"]
        acked = [s for s, p in people.items() if p.get("stuck") and p.get("stuck_ack") == p["stuck"]["key"]]
        self.assertEqual(sorted(single + acked + [x["person"] for x in cards[0]["people"]]),
                         sorted(x["person"] for x in b["columns"]["stuck"]))

    def test_invite_is_flagged_never_drafted(self):
        drafts = self.h.get("/api/people")["drafts"].values()
        self.assertFalse([d for d in drafts if d.get("kind") == "workspace_invite"])
        self.assertFalse([d for d in drafts if d["person"] == "SU-0045" and d.get("job") == "onboarding"])

    def test_header_stuck_matches_the_column(self):
        self.assertEqual(self.board["header"]["stuck"], len(self.board["columns"]["stuck"]))
        self.assertEqual(self.result["onboarding"]["stuck"], len(self.board["columns"]["stuck"]))

    def test_mark_handled_clears_needs_you_but_stays_stuck(self):
        status, r = self.h.post("/api/people/SU-0045/handled", {"kind": "stuck", "note": "asked the CTO"})
        self.assertEqual(status, 200, r)
        b = self.h.get("/api/board")
        listed = [x["person"] for i in b["needs_you"] if i["kind"] == "stuck_summary" for x in i["people"]]
        self.assertTrue(listed)
        self.assertNotIn("SU-0045", listed)
        self.assertIn("SU-0045", [x["person"] for x in b["columns"]["stuck"]])

    def test_placed_people_get_their_missing_agreement_drafted(self):
        # Alex is on the roster by event day and never got the agreement (pack README).
        drafts = self.h.get("/api/people")["drafts"].values()
        ag = [d for d in drafts if d["person"] == "SU-ALEX" and d.get("kind") == "agreement"]
        self.assertEqual(len(ag), 1)
        self.assertEqual(ag[0]["status"], "pending")
        self.assertTrue(ag[0]["required_lines"])


class AlexJourney(unittest.TestCase):
    """From Alex's signup, through the welcome, agreement, reminder, signature and check-in."""

    @classmethod
    def setUpClass(cls):
        cls.h = Harness(mock_port=8813, app_port=8814, fake_client=FakeClient(reply=scripted))
        cls.h.post("/api/run", {})

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def drafts(self, kind=None):
        return [d for d in self.h.get("/api/people")["drafts"].values()
                if d["person"] == "SU-ALEX" and (kind is None or d.get("kind") == kind)]

    def alex(self):
        return self.h.get("/api/people")["people"]["SU-ALEX"]

    def test_1_welcome_approval_records_the_promise_and_the_task(self):
        welcome = self.drafts("first_reply")[0]
        status, r = self.h.post(f"/api/drafts/{welcome['id']}/approve", {})
        self.assertEqual(status, 200, r)
        st = self.h.app.store.load()
        pr = [x for x in st["promises"].values() if x["person"] == "SU-ALEX"]
        self.assertEqual([(x["step"], x["due"], x["kept"]) for x in pr], [("agreement_sent", "2026-11-04", None)])
        self.assertEqual(self.alex()["steps"]["first_task_offered"], "2026-11-02")

    def test_2_next_run_drafts_the_agreement_and_waits(self):
        status, r = self.h.post("/api/run", {})
        self.assertEqual(r["onboarding"]["drafts"], 1)
        ag = self.drafts("agreement")
        self.assertEqual(len(ag), 1)
        self.assertEqual(ag[0]["status"], "pending")
        self.assertIn("volunteer agreement", ag[0]["body"])
        self.assertIn("No is a perfectly good answer", ag[0]["body"])   # photo question, asked once with it
        self.assertEqual(len(self.h.mock.get("/outbox")["items"]), 1)    # only the welcome
        self.assertIn("SU-ALEX", [x["person"] for x in self.h.get("/api/board")["columns"]["needs_you"]])

    def test_3_ac22_promise_past_due_moves_alex_to_stuck(self):
        self.h.post("/api/clock/advance", {"to": at("2026-11-05")})
        b = self.h.get("/api/board")
        self.assertIn("SU-ALEX", [x["person"] for x in b["columns"]["stuck"]])
        item = next(i for i in b["needs_you"] if i["person"] == "SU-ALEX" and i["kind"] == "stuck")
        self.assertIn("send the volunteer agreement by 2026-11-04", item["reason"])
        self.assertTrue(self.alex()["stuck"]["key"].startswith("promise:"))

    def test_4_approving_the_agreement_keeps_the_promise(self):
        ag = self.drafts("agreement")[0]
        status, r = self.h.post(f"/api/drafts/{ag['id']}/approve", {})
        self.assertEqual(status, 200, r)
        st = self.h.app.store.load()
        kept = {x["step"]: x["kept"] for x in st["promises"].values() if x["person"] == "SU-ALEX"}
        self.assertEqual(kept["agreement_sent"], "2026-11-05")
        self.assertIsNone(kept["workspace_invite"])        # promised once the agreement is signed
        self.assertNotIn("stuck", self.alex())
        self.assertEqual(self.alex()["step"], "Agreement signed")

    def test_5_one_reminder_after_five_days(self):
        self.h.post("/api/clock/advance", {"to": at("2026-11-09")})
        self.h.post("/api/run", {})
        self.assertEqual(self.drafts("agreement_reminder"), [])
        self.h.post("/api/clock/advance", {"to": at("2026-11-10")})
        self.h.post("/api/run", {})
        self.h.post("/api/run", {})
        rem = self.drafts("agreement_reminder")
        self.assertEqual(len(rem), 1)
        self.assertIn("November 5", rem[0]["body"])

    def test_6_signed_then_missing_invite_is_stuck(self):
        status, r = self.h.post("/api/people/SU-ALEX/steps", {"step": "agreement_signed", "on": "2026-11-10"})
        self.assertEqual(status, 200, r)
        st = self.h.app.store.load()
        inv = next(x for x in st["promises"].values() if x["step"] == "workspace_invite")
        self.assertEqual(inv["due"], "2026-11-10")
        self.h.post("/api/clock/advance", {"to": at("2026-11-11")})
        p = self.alex()
        self.assertEqual(p["stuck"]["step"], "workspace_invite")

    def test_7_checkin_after_the_first_task(self):
        self.h.post("/api/people/SU-ALEX/steps", {"step": "workspace_invite", "on": "2026-11-11"})
        self.assertNotIn("stuck", self.alex())
        self.h.post("/api/clock/advance", {"to": at("2026-11-17")})
        # the mock now shows the first task done (TC-005, Nov 17), so a check-in is due
        self.h.post("/api/run", {})
        ci = self.drafts("checkin")
        self.assertEqual(len(ci), 1)
        self.assertEqual(ci[0]["status"], "pending")
        # On Nov 17 no other open editing task exists yet (OPP-203 is posted Nov 20), so none is offered.
        self.assertIsNone(ci[0]["opp_id"])
        status, r = self.h.post(f"/api/drafts/{ci[0]['id']}/approve", {})
        self.assertEqual(status, 200, r)
        self.assertEqual(self.alex()["steps"]["checkin"], "2026-11-17")
        self.assertEqual(self.alex()["step"], "All steps done")
        # the reminder became moot when the agreement was signed, so it no longer waits in Needs you
        self.assertEqual(self.drafts("agreement_reminder")[0]["status"], "withdrawn")
        self.assertIn("SU-ALEX", [x["person"] for x in self.h.get("/api/board")["columns"]["done"]])

    def test_8_bad_step_and_future_date_are_refused(self):
        status, _ = self.h.post("/api/people/SU-ALEX/steps", {"step": "fly_to_the_moon"})
        self.assertEqual(status, 400)
        status, _ = self.h.post("/api/people/SU-ALEX/steps", {"step": "checkin", "on": "2027-01-01"})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
