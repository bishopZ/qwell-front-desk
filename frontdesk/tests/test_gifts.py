import csv
import io
import unittest

from frontdesk import gifts
from frontdesk.messages import has_required_lines
from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import Harness

NOTICE = "Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017."


class Parse(unittest.TestCase):
    def test_fixed_notice_parses(self):
        row, complete = gifts.parse(NOTICE)
        self.assertTrue(complete)
        self.assertEqual(row, {"date": "2026-12-10", "donor": "Juniper Circle", "amount": 250,
                               "purpose": "volunteer training", "reference": "DEMO-017"})

    def test_unreadable_notice_gives_empty_editable_row(self):
        row, complete = gifts.parse("someone gave some money")
        self.assertFalse(complete)
        self.assertEqual(set(row.values()), {""})


def thank_you_reply(kw):
    # A model reply that forgets the footer; code must add it.
    return {"subject": "Thank you, Juniper Circle",
            "body": "Hi Juniper Circle,\n\nThank you for your $250 gift for volunteer training. "
                    "It helps new volunteers get ready to help.\n\nThe QWELL team"}


class GiftFlow(unittest.TestCase):
    """AC-18 and AC-12 through the server, with a fake Claude."""

    @classmethod
    def setUpClass(cls):
        cls.fake = FakeClient(reply=thank_you_reply)
        cls.h = Harness(mock_port=8801, app_port=8802, fake_client=cls.fake)

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def test_ac18_paste_approve_duplicate_csv(self):
        status, r = self.h.post("/api/gifts", {"text": NOTICE})
        self.assertEqual(status, 200)
        self.assertFalse(r["duplicate"])
        self.assertEqual(r["gift"]["source"], NOTICE)

        status, g = self.h.post("/api/gifts/DEMO-017/approve", {})
        self.assertEqual(status, 200)
        self.assertEqual(g["status"], "approved")
        ty = g["thank_you"]
        self.assertTrue(ty["names_purpose"])
        self.assertTrue(ty["required_lines"])          # AC-12, footer added by code
        self.assertTrue(has_required_lines(ty["body"]))

        status, r = self.h.post("/api/gifts", {"text": NOTICE})   # paste again
        self.assertTrue(r["duplicate"])
        self.assertEqual(r["gift"]["duplicates_seen"], 1)

        listing = self.h.get("/api/gifts")
        self.assertEqual(listing["total"], 250)
        self.assertEqual(len(listing["gifts"]), 1)
        self.assertEqual(sum(1 for x in listing["gifts"] if x.get("thank_you")), 1)
        calls = [q for q in self.fake.requests if q["tool_choice"]["name"] == "draft_message"]
        self.assertEqual(len(calls), 1)                 # one thank-you, not two

        rows = list(csv.DictReader(io.StringIO(self.h.get("/api/gifts.csv", raw=True))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(sum(float(x["amount"]) for x in rows), 250)
        self.assertEqual(rows[0]["purpose"], "volunteer training")

        status, g = self.h.post("/api/gifts/DEMO-017/thank-you",
                                {"body": "Thanks for the gift for volunteer training.", "approve": True})
        self.assertEqual(g["thank_you"]["status"], "approved")
        self.assertTrue(g["thank_you"]["required_lines"])   # edited text still gets the footer

    def test_unknown_gift_is_404(self):
        status, _ = self.h.post("/api/gifts/NOPE-1/approve", {})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
