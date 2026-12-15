"""Task 8: Alex's weeks on the clock (FR-14, AC-15, AC-16, the survey rule)."""
import json
import unittest

from frontdesk.jobs.onboarding import NEUTRAL
from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import Harness
from frontdesk.tests.test_intake import scripted


class AlexWeeks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = FakeClient(reply=scripted)
        cls.h = Harness(mock_port=8815, app_port=8816, fake_client=cls.fake)
        cls.h.post("/api/run", {})
        welcome = next(d for d in cls.h.get("/api/people")["drafts"].values() if d["person"] == "SU-ALEX")
        status, r = cls.h.post(f"/api/drafts/{welcome['id']}/approve", {})
        assert status == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def alex(self):
        return self.h.get("/api/people")["people"]["SU-ALEX"]

    def store(self):
        return self.h.app.store.load()

    def test_1_ac15_smaller_task_after_availability_drop(self):
        self.h.post("/api/clock/advance", {"to": "availability_drop"})
        status, r = self.h.post("/api/run", {})
        self.assertEqual(status, 200, r)
        self.assertEqual(self.alex()["minutes_per_week"], 15)
        self.assertEqual(self.alex()["minutes_changed_by"], "AX-08")
        nxt = [d for d in self.h.get("/api/people")["drafts"].values()
               if d["person"] == "SU-ALEX" and d.get("kind") == "next_task"]
        self.assertEqual(len(nxt), 1)
        opps = {o["opp_id"]: o for o in self.h.mock.get("/org/opportunities")}
        self.assertLessEqual(opps[nxt[0]["opp_id"]]["minutes_needed"], 15)
        self.assertEqual(nxt[0]["status"], "pending")
        self.assertIn("AX-08", nxt[0]["why"])
        # approving the offer records it as an assignment
        status, r = self.h.post(f"/api/drafts/{nxt[0]['id']}/approve", {})
        self.assertEqual(status, 200, r)
        self.assertTrue(r["draft"]["assignment_id"].startswith("AS-"))

    def test_2_emails_are_read_once(self):
        calls = len(self.fake.requests)
        status, r = self.h.post("/api/run", {})
        self.assertEqual(r["onboarding"]["emails_read"], 0)
        self.assertEqual(r["onboarding"]["drafts"], 0)
        self.assertEqual(len(self.fake.requests), calls)

    def test_3_only_email_channel_from_known_people(self):
        inbox = self.store()["inbox"]
        self.assertEqual(sorted(inbox), ["AX-05", "AX-06", "AX-08"])   # no web form, no gift platform

    def test_4_ac16_appeal_refused_update_allowed(self):
        self.h.post("/api/clock/advance", {"to": "appeals_paused"})
        self.h.post("/api/run", {})
        self.assertIn("fundraising_appeals", self.alex()["paused_purposes"])
        # the outbox itself refuses an appeal to Alex
        status = None
        try:
            self.h.mock.post("/outbox", {"to": "alex.reyes@example.net", "channel": "email",
                                         "purpose": "fundraising_appeals", "subject": "Year-end",
                                         "body": 'From QWELL. Reply "stop" to opt out.'})
        except Exception as e:
            status = getattr(e, "status", None)
        self.assertEqual(status, 409)

        def plant(st):
            for did, purpose in (("DR-9001", "fundraising_appeals"), ("DR-9002", "program_updates")):
                st["drafts"][did] = {"id": did, "person": "SU-ALEX", "job": "onboarding", "kind": "test",
                                     "purpose": purpose, "channel": "email", "subject": f"Test {purpose}",
                                     "body": 'From QWELL. Reply "stop" to opt out.', "status": "pending",
                                     "edited": False}
        self.h.app.store.update(plant)
        status, r = self.h.post("/api/drafts/DR-9001/approve", {})
        self.assertTrue(r["blocked"])
        self.assertIn("paused", r["draft"]["block_reason"])
        status, r = self.h.post("/api/drafts/DR-9002/approve", {})
        self.assertFalse(r["blocked"], r)
        self.assertEqual(r["draft"]["status"], "approved")

    def test_5_survey_mention_is_not_stored(self):
        self.h.post("/api/clock/advance", {"to": "event_day"})
        self.h.post("/api/run", {})
        st = self.store()
        self.assertIn("AX-15", st["inbox"])
        self.assertEqual(st["inbox"]["AX-15"]["summary"], NEUTRAL)
        self.assertEqual(st["inbox"]["AX-15"]["changes"], {})
        dump = json.dumps({"people": st["people"], "inbox": st["inbox"], "promises": st["promises"]}).lower()
        for word in ("survey", "wellbeing", "greater"):
            self.assertNotIn(word, dump)

    def test_6_no_email_text_or_address_stored(self):
        dump = json.dumps(self.store()).lower()
        self.assertNotIn("alex.reyes@example.net", dump)
        self.assertNotIn("new job", dump)   # words from Alex's Nov 24 email body

    def test_7_request_for_a_person_goes_to_needs_you(self):
        self.h.post("/api/clock/advance", {"to": "tax_summary_request"})
        self.h.post("/api/run", {})
        items = [i for i in self.h.get("/api/board")["needs_you"] if i["kind"] == "email"]
        self.assertEqual([i["message_id"] for i in items], ["AX-20"])
        status, r = self.h.post("/api/people/SU-ALEX/handled", {"kind": "email", "message_id": "AX-20"})
        self.assertEqual(status, 200, r)
        self.assertFalse([i for i in self.h.get("/api/board")["needs_you"] if i["kind"] == "email"])


class CrisisEmail(unittest.TestCase):
    """Crisis words in an email go to a person, urgent, before any model call."""

    def test_crisis_email_skips_the_model(self):
        import tempfile
        from pathlib import Path
        from frontdesk import settings as settings_mod
        from frontdesk.claude import Claude
        from frontdesk.jobs.onboarding import Onboarding
        from frontdesk.store import Store

        class Mock:
            def get(self, path, **kw):
                assert path == "/test-inbox", path
                return {"messages": [{"message_id": "T-1", "channel": "email", "from_email": "sam@example.org",
                                      "received_at": "2026-12-01T09:00:00-06:00", "subject": "hi",
                                      "body": "Honestly I don't want to be alive anymore."}]}
        tmp = tempfile.TemporaryDirectory()
        store = Store(Path(tmp.name) / "s.json")
        store.update(lambda st: st["people"].update({"SU-T": {"first_name": "Sam", "outcome": "move_forward"}}))
        fake = FakeClient(reply=scripted)
        claude = Claude(settings_mod.load(), store=store, client=fake, error_log=Path(tmp.name) / "e.log")
        job = Onboarding(Mock(), claude, store, settings_mod.load())
        n = job.read_inbox("2026-12-01T10:00:00-06:00",
                           [{"signup_id": "SU-T", "email": "sam@example.org", "first_name": "Sam"}])
        self.assertEqual(n, 1)
        self.assertEqual(fake.requests, [])
        rec = store.load()["inbox"]["T-1"]
        self.assertTrue(rec["needs_person"]["urgent"])
        self.assertNotIn("alive", json.dumps(store.load()))
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
