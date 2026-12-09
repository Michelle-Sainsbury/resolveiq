import copy
import json
from datetime import date
from pathlib import Path
import unittest

from resolveiq.pipeline import build_brief_from_tickets

ROOT = Path(__file__).resolve().parent.parent


class SharedPipelineTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "data/tickets/tickets.json").read_bytes()
        self.tickets = json.loads(self.raw)
        self.before = copy.deepcopy(self.tickets)

    def tearDown(self):
        self.assertEqual((ROOT / "data/tickets/tickets.json").read_bytes(), self.raw)
        self.assertEqual(self.tickets, self.before)

    def test_shared_pipeline_builds_the_existing_demo_results(self):
        brief = build_brief_from_tickets(self.tickets, assessment_date=date(2026, 11, 4))
        self.assertEqual(brief["assessment_date"], "2026-11-04")
        self.assertEqual(brief["counts"]["records_in_batch"]["count"], 20)
        self.assertEqual(brief["operational_actions_require_human_approval"], True)
        self.assertEqual(
            {client["client_id"]: client["counts"]["total"]["count"] for client in brief["clients"]},
            {"Client A": 10, "Client B": 8, "Client C": 1},
        )
        self.assertEqual(brief["counts"]["records_in_batch_review_queue"]["count"], 1)

    def test_pipeline_requires_an_explicit_list_and_date(self):
        for tickets, day, error in (({}, date(2026, 11, 4), TypeError),
                                    ([], "2026-11-04", TypeError)):
            with self.subTest(tickets=tickets, day=day), self.assertRaises(error):
                build_brief_from_tickets(tickets, assessment_date=day)


if __name__ == "__main__":
    unittest.main()
