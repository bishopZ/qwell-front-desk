import csv
import unittest
from pathlib import Path

from frontdesk import rules

REPO = Path(__file__).resolve().parents[2]
SIGNUPS = list(csv.DictReader(open(REPO / "data/org-ops/volunteer-journey/signups.csv", encoding="utf-8")))
BY_ID = {s["signup_id"]: s for s in SIGNUPS}


class Rules(unittest.TestCase):
    def test_ac7_duplicates_linked(self):
        primary = rules.link_duplicates(SIGNUPS)
        self.assertEqual(primary["SU-0038"], "SU-0009")
        self.assertEqual(primary["SU-0009"], "SU-0009")
        self.assertEqual(sum(1 for k, v in primary.items() if k != v), 1)  # only one planted pair

    def test_ac4_business_and_access_go_to_a_person(self):
        self.assertIn("Business", rules.code_triage(BY_ID["SU-0044"])[0])
        self.assertIn("Access", rules.code_triage(BY_ID["SU-0031"])[0])
        self.assertIsNone(rules.code_triage(BY_ID["SU-ALEX"]))

    def test_ac5_crisis_is_urgent(self):
        fixture = {"how_to_help": "Volunteer", "skills_free_text": "I can help with events.",
                   "availability_free_text": "Honestly some days I don't want to be alive, but helping might help.",
                   "interests_free_text": "", "notes": None}
        reason, urgent = rules.code_triage(fixture)
        self.assertTrue(urgent)
        self.assertEqual(len(rules.CRISIS_RESOURCES), 4)

    def test_consent_from_form_when_no_record(self):
        ok, _ = rules.consent(BY_ID["SU-ALEX"], None)
        self.assertTrue(ok)
        no_asks = dict(BY_ID["SU-ALEX"], ok_to_contact_for="program_updates")
        ok, why = rules.consent(no_asks, None)
        self.assertFalse(ok)
        self.assertIn("Did not tick", why)

    def test_consent_record_wins(self):
        prefs = {"entities": [{"do_not_contact": False, "preferences": [
            {"purpose": "volunteer_asks", "status": "paused"}]}]}
        self.assertFalse(rules.consent(BY_ID["SU-ALEX"], prefs)[0])
        dnc = {"entities": [{"do_not_contact": True, "preferences": []}]}
        self.assertEqual(rules.consent(BY_ID["SU-ALEX"], dnc), (False, "On the do-not-contact list."))

    def test_fit(self):
        opp = {"opp_id": "OPP-X", "minutes_needed": 90, "remote_ok": False}
        self.assertFalse(rules.check_fit(opp, 30, False, {})[0])
        self.assertFalse(rules.check_fit(dict(opp, minutes_needed=20), None, True, {"respect_remote_only": True})[0])
        self.assertTrue(rules.check_fit(dict(opp, minutes_needed=20, remote_ok=True), 40, True, {})[0])

    def test_shortlist_matches_skills_at_word_starts(self):
        from frontdesk import settings
        opps = [{"opp_id": "T", "skills": "Spanish;translation", "remote_ok": True, "minutes_needed": 30},
                {"opp_id": "D", "skills": "driving", "remote_ok": False, "minutes_needed": 60}]
        rules_cfg = settings.load()["fit_rules"]
        self.assertEqual([o["opp_id"] for o in rules.shortlist(BY_ID["SU-0001"], opps, rules_cfg)], ["T"])
        healthcare = dict(BY_ID["SU-ALEX"], interests_free_text="affirming healthcare")
        self.assertNotIn("D", [o["opp_id"] for o in rules.shortlist(healthcare, opps, rules_cfg)])

    def test_quote_must_be_their_words(self):
        self.assertTrue(rules.quote_found("good at catching typos", rules.free_text(BY_ID["SU-ALEX"])))
        self.assertFalse(rules.quote_found("loves spreadsheets", rules.free_text(BY_ID["SU-ALEX"])))


if __name__ == "__main__":
    unittest.main()
