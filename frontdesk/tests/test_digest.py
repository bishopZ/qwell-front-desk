"""Task 9: the CEO digest (FR-13, NFR-4). Numbers from code; prose checked."""
import json
import unittest

from frontdesk.jobs import digest as dg
from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import REPO, Harness
from frontdesk.tests.test_intake import scripted

SAMPLE = REPO / "data/org-ops/volunteer-journey/examples/weekly-digest-sample.counts.json"


class NumberCheck(unittest.TestCase):
    def test_reads_digits_and_words(self):
        self.assertEqual(dg.numbers_in("7 people, twenty-three drafts, 1,250 and twelve; no one else"), [7, 23, 1250, 12])

    def test_catches_a_wrong_number_in_any_form(self):
        facts = {"a": 7, "b": 15}
        self.assertIsNone(dg.prose_problem("There were 7 signups and fifteen wait.", facts))
        self.assertIsNone(dg.prose_problem("Of these, 7 have waited more than 21 days.", facts))
        self.assertIsNotNone(dg.prose_problem("21 people have waited.", facts))
        for bad in ("There were 8 signups.", "Eight signups came in.", "About half replied.", "7% replied.",
                    "7.5 a day.", "A dozen wait.", ""):
            self.assertIsNotNone(dg.prose_problem(bad, facts), bad)

    def test_last_full_week(self):
        self.assertEqual(dg.last_full_week("2026-12-14"), ("2026-12-07", "2026-12-13"))   # Monday
        self.assertEqual(dg.last_full_week("2026-12-13"), ("2026-11-30", "2026-12-06"))   # Sunday isn't over


class AgainstThePackSample(unittest.TestCase):
    def test_numbers_equal_the_samples_counts(self):
        h = Harness(mock_port=8831, app_port=8832, fake_client=FakeClient(reply=scripted))
        try:
            h.mock.post("/clock/advance", {"to": "2026-11-16T09:00:00-06:00"})
            g = h.get("/api/digest")
            want = json.loads(SAMPLE.read_text())
            self.assertEqual(g["as_of"], want["as_of"])
            for k in ("people", "active", "inactive", "never_activated", "paused", "withdrawn", "never_no_reply",
                      "never_replied_no_offer", "never_offered_not_done", "no_reply_over_21_days"):
                self.assertEqual(g["numbers"][k], want[k], k)
            for k in ("new_signups", "first_replies", "agreements_signed", "first_tasks_offered", "first_tasks_done"):
                self.assertEqual(g["week"][k], want["week"][k], k)
        finally:
            h.close()


class AtEventDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = FakeClient(reply=scripted)
        cls.h = Harness(mock_port=8833, app_port=8834, fake_client=cls.fake)
        cls.h.post("/api/clock/advance", {"to": "event_day"})
        status, r = cls.h.post("/api/run", {})
        assert status == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def setUp(self):
        self.fake.reply = scripted
        self.h.app.settings["paused"] = False

    def test_numbers_match_activation_and_the_store(self):
        g, b = self.h.get("/api/digest"), self.h.get("/api/board")
        act = self.h.mock.activation(as_of=g["as_of"])
        self.assertEqual({k: g["numbers"][k] for k in act["counts"]}, act["counts"])
        self.assertEqual(g["numbers"]["people"], len(act["items"]))
        self.assertEqual(sum(x["n"] for x in g["sections"]["never"]), act["counts"]["never_activated"])
        self.assertEqual(g["now"]["stuck"], b["header"]["stuck"])
        self.assertEqual(sum(x["count"] for x in g["stuck_by_step"]), b["header"]["stuck"])
        drafts = self.h.get("/api/people")["drafts"].values()
        self.assertEqual(g["now"]["drafts_waiting"], sum(1 for d in drafts if d["status"] in ("pending", "blocked")))
        self.assertIn("SU-0044", [x["person"] for x in g["exceptions"]])
        self.assertIn("CTO", [a["owner"] for a in g["actions"]])   # SU-0045's invite

    def test_good_prose_is_kept_and_shown(self):
        status, g = self.h.post("/api/digest", {})
        self.assertEqual(status, 200, g)
        self.assertIn(str(g["week"]["new_signups"]), g["prose"])
        self.assertEqual(self.h.get("/api/digest")["prose"], g["prose"])

    def test_planted_wrong_number_drops_the_prose(self):
        self.fake.reply = {"prose": "Last week 999 people signed up."}
        _, g = self.h.post("/api/digest", {})
        self.assertIsNone(g["prose"])
        self.assertIn("999", g["prose_note"])
        g = self.h.get("/api/digest")
        self.assertIsNone(g["prose"])
        self.assertTrue(g["sections"]["week"])   # the plain list is still there

    def test_no_names_go_to_the_model(self):
        self.h.post("/api/digest", {})
        sent = json.dumps([r for r in self.fake.requests if r["tool_choice"]["name"] == "digest_prose"][-1])
        self.assertNotIn("SU-", sent)
        for x in self.h.get("/api/digest")["exceptions"]:
            self.assertNotIn(x["first_name"], sent)

    def test_paused_makes_no_call(self):
        n = len(self.fake.requests)
        self.h.app.settings["paused"] = True
        _, g = self.h.post("/api/digest", {})
        self.assertEqual(len(self.fake.requests), n)
        self.assertIsNone(g["prose"])
        self.assertIn("paused", g["prose_note"])

    def test_z_old_prose_is_hidden_and_a_reply_counts_once_numbers_change(self):
        self.h.post("/api/digest", {})
        before = self.h.get("/api/digest")
        self.assertTrue(before["prose"])
        d = next(x for x in self.h.get("/api/people")["drafts"].values()
                 if x["job"] == "intake" and x["status"] == "pending")
        status, r = self.h.post(f"/api/drafts/{d['id']}/approve", {})
        self.assertFalse(r["blocked"], r)
        after = self.h.get("/api/digest")
        self.assertIsNone(after["prose"])
        self.assertEqual(after["now"]["drafts_waiting"], before["now"]["drafts_waiting"] - 1)


if __name__ == "__main__":
    unittest.main()
