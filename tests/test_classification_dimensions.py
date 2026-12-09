import copy
import json
from datetime import date
from pathlib import Path
import unittest

from resolveiq import assess_normalized_ticket, normalize_json_ticket


DAY = date(2026, 11, 16)
ROOT = Path(__file__).resolve().parent.parent


ROUND_ONE = [
    {"ticket_id": "E-201", "client_id": "Client Cedar", "owner": "Morgan", "status": "open", "due_date": "2026-11-19", "dependencies": []},
    {"ticket_id": "E-202", "client_id": "Client Birch", "owner": "Avery", "status": "blocked", "due_date": "2026-11-21", "dependencies": ["E-299"]},
    {"ticket_id": "E-203", "client_id": "Client Cedar", "owner": None, "status": "in_progress", "due_date": "2026-11-13", "dependencies": []},
    {"ticket_id": "E-204", "client_id": "Client Birch", "owner": "Taylor", "status": "open", "due_date": "2026-11-17", "dependencies": []},
    {"ticket_id": "E-205", "client_id": "Client Cedar", "owner": "Morgan", "status": "completed", "due_date": "2026-11-03", "dependencies": []},
    {"ticket_id": "E-206", "client_id": "Client Birch", "owner": "Taylor", "status": "open", "due_date": "2026-11-14", "dependencies": []},
    {"ticket_id": "E-207", "client_id": "Client Cedar", "owner": "Avery", "status": "open", "due_date": "2026-11-25", "dependencies": ["E-207"]},
    {"ticket_id": "E-208", "client_id": "Client Birch", "owner": "Morgan", "status": "open", "due_date": "2026-11-30", "dependencies": ["E-251", "E-251"]},
    {"ticket_id": "E-209", "owner": "Taylor", "status": "open", "due_date": "2026-11-18", "dependencies": []},
    {"ticket_id": "E-210", "client_id": "Client Cedar", "owner": "Avery", "status": "blocked", "due_date": "2026-11-12", "dependencies": []},
    {"ticket_id": "E-211", "client_id": "Client Birch", "owner": "Morgan", "status": "cancelled", "due_date": "2026-11-10", "dependencies": []},
    {"ticket_id": "E-212", "client_id": "Client Cedar", "owner": "Taylor", "status": "in_progress", "due_date": "2026/11/20", "dependencies": []},
]

ROUND_ONE_EXPECTED = {
    "E-201": ("Medium", False, []),
    "E-202": ("High", False, []),
    "E-203": ("High", True, ["owner"]),
    "E-204": ("Medium", False, []),
    "E-205": ("Low", False, []),
    "E-206": ("High", False, []),
    "E-207": ("Low", True, ["dependencies[0]"]),
    "E-208": ("Low", True, ["dependencies[1]"]),
    "E-209": ("Medium", True, ["client_id"]),
    "E-210": ("High", True, ["dependencies"]),
    "E-211": ("Low", False, []),
    "E-212": ("Undetermined", True, ["due_date"]),
}

ROUND_TWO_EXPECTED = {
    "T-101": ("High", False, []),
    "T-102": ("Undetermined", True, ["owner", "due_date", "dependencies"]),
    "T-103": ("Low", False, []),
    "T-104": ("Low", False, []),
    "T-105": ("Low", False, []),
    "T-106": ("High", True, ["owner"]),
    "T-107": ("High", False, []),
    "T-108": ("High", False, []),
}


class ClassificationDimensionTests(unittest.TestCase):
    def assess(self, ticket):
        return assess_normalized_ticket(
            normalize_json_ticket(ticket), assessment_date=DAY
        )

    def test_original_evaluation_cases_keep_the_two_dimensions(self):
        fixtures = json.loads((ROOT / "data/tickets/tickets.json").read_text())
        round_two = [ticket for ticket in fixtures if ticket["ticket_id"] in ROUND_TWO_EXPECTED]
        cases = ROUND_ONE + round_two
        self.assertEqual(len(cases), 20)
        expected = {**ROUND_ONE_EXPECTED, **ROUND_TWO_EXPECTED}
        for ticket in cases:
            with self.subTest(ticket=ticket["ticket_id"]):
                result = self.assess(ticket)
                risk = result["risk"]
                review = risk["human_review"]
                self.assertEqual(risk["operational_risk"]["classification"], expected[ticket["ticket_id"]][0])
                self.assertEqual(review["required"], expected[ticket["ticket_id"]][1])
                self.assertEqual([reason["field"] for reason in review["reasons"]], expected[ticket["ticket_id"]][2])
                self.assertEqual(result["requires_human_review"], review["required"])
                self.assertEqual(risk["classification"],
                                 "Needs Human Review" if review["required"] else risk["operational_risk"]["classification"])
                self.assertTrue(result["operational_actions_require_human_approval"])
                self.assertTrue(risk["operational_actions_require_human_approval"])
                self.assertTrue(all(f["classification"] in {"High", "Medium", "Low"}
                                    for f in risk["operational_risk"]["findings"]))

    def test_review_does_not_hide_independent_risk_findings(self):
        examples = {
            "E-203": ("High", "overdue"),
            "E-209": ("Medium", "approaching_deadline"),
            "E-210": ("High", "blocked"),
        }
        for ticket in ROUND_ONE:
            if ticket["ticket_id"] not in examples:
                continue
            with self.subTest(ticket=ticket["ticket_id"]):
                result = self.assess(ticket)
                risk_class, rule = examples[ticket["ticket_id"]]
                self.assertTrue(result["risk"]["human_review"]["required"])
                self.assertEqual(result["risk"]["operational_risk"]["classification"], risk_class)
                self.assertIn(rule, [finding["rule"] for finding in result["risk"]["operational_risk"]["findings"]])
        t106 = json.loads((ROOT / "data/tickets/tickets.json").read_text())[5]
        result = self.assess(t106)
        self.assertTrue(result["risk"]["human_review"]["required"])
        self.assertEqual(result["risk"]["operational_risk"]["classification"], "High")
        self.assertIn("overdue", [f["rule"] for f in result["risk"]["operational_risk"]["findings"]])

    def test_review_reasons_keep_evidence_and_provenance(self):
        result = self.assess(ROUND_ONE[2])
        reason = result["risk"]["human_review"]["reasons"][0]
        self.assertEqual((reason["field"], reason["code"]), ("owner", "missing"))
        self.assertEqual(reason["evidence"], [{"field": "owner", "present": True, "value": None}])
        self.assertEqual(reason["source_evidence"][0]["provenance"]["evidence"][0]["path"], "owner")
        overdue = result["risk"]["operational_risk"]["findings"][0]
        self.assertEqual(overdue["source_evidence"][1]["field"], "due_date")
        self.assertEqual(overdue["source_evidence"][1]["provenance"]["evidence"][0]["path"], "due_date")

    def test_portfolio_counts_review_and_risk_as_separate_dimensions(self):
        from resolveiq.brief import build_portfolio_brief
        from resolveiq.dashboard import check_brief

        record = copy.deepcopy(ROUND_ONE[2])
        assessment = self.assess(record)
        brief = build_portfolio_brief([assessment], assessment_date=DAY)
        check_brief(brief)
        client = brief["clients"][0]
        self.assertEqual(client["operational_risk_counts"]["high"]["count"], 1)
        self.assertEqual(client["human_review_required"]["count"], 1)
        self.assertEqual(client["counts"]["high"]["count"], 0)  # compatibility grouping only
        self.assertEqual(client["counts"]["human_review"]["count"], 1)

    def test_missing_operational_evidence_is_undetermined_not_low(self):
        for ticket in (
            {"ticket_id": "X", "client_id": "C", "owner": "A", "status": "open", "due_date": None, "dependencies": []},
            {"ticket_id": "X", "client_id": "C", "owner": "A", "status": "unknown", "due_date": "2026-11-17", "dependencies": []},
        ):
            with self.subTest(ticket=ticket):
                risk = self.assess(ticket)["risk"]
                self.assertEqual(risk["operational_risk"]["classification"], "Undetermined")
                self.assertTrue(risk["human_review"]["required"])

    def test_assessment_does_not_change_ticket_data(self):
        ticket = copy.deepcopy(ROUND_ONE[2])
        before = copy.deepcopy(ticket)
        self.assess(ticket)
        self.assertEqual(ticket, before)

    def test_operational_deadline_boundaries_and_approval(self):
        from datetime import timedelta

        base = {
            "ticket_id": "BOUNDARY", "client_id": "Client A", "owner": "Owner",
            "status": "open", "dependencies": [],
        }
        for days, expected in ((-1, "High"), (0, "Medium"), (3, "Medium"), (4, "Low")):
            with self.subTest(days=days):
                ticket = {**base, "due_date": (DAY + timedelta(days=days)).isoformat()}
                result = self.assess(ticket)
                risk = result["risk"]
                self.assertEqual(risk["operational_risk"]["classification"], expected)
                self.assertFalse(risk["human_review"]["required"])
                self.assertTrue(result["operational_actions_require_human_approval"])
                self.assertTrue(risk["operational_actions_require_human_approval"])
                if days in (0, 3, 4, -1):
                    self.assertEqual(risk["operational_risk"]["findings"][0]["evidence"][-1]["value"], ticket["due_date"])

    def test_blocked_completed_and_cancelled_status_rules(self):
        base = {
            "ticket_id": "STATUS", "client_id": "Client A", "owner": "Owner",
            "due_date": "2026-11-30", "dependencies": ["T-900"],
        }
        blocked = self.assess({**base, "status": "blocked"})["risk"]
        self.assertEqual(blocked["operational_risk"]["classification"], "High")
        self.assertIn("blocked", [f["rule"] for f in blocked["operational_risk"]["findings"]])
        for status in ("completed", "cancelled"):
            with self.subTest(status=status):
                risk = self.assess({**base, "status": status})["risk"]
                self.assertEqual(risk["operational_risk"]["classification"], "Low")
                self.assertFalse(risk["human_review"]["required"])

    def test_missing_malformed_and_contradictory_data_preserve_both_dimensions(self):
        base = {
            "ticket_id": "QUALITY", "client_id": "Client A", "owner": "Owner",
            "status": "open", "due_date": "2026-11-17", "dependencies": [],
        }
        missing_owner = self.assess({**base, "owner": None})["risk"]
        self.assertEqual(missing_owner["operational_risk"]["classification"], "Medium")
        self.assertTrue(missing_owner["human_review"]["required"])
        self.assertEqual(missing_owner["human_review"]["reasons"][0]["field"], "owner")

        malformed_date = self.assess({**base, "due_date": "tomorrow"})["risk"]
        self.assertEqual(malformed_date["operational_risk"]["classification"], "Undetermined")
        self.assertTrue(malformed_date["human_review"]["required"])
        self.assertEqual(malformed_date["human_review"]["reasons"][0]["field"], "due_date")

        for dependencies in (["T-9", "T-9"], ["QUALITY"]):
            with self.subTest(dependencies=dependencies):
                ticket = {**base, "dependencies": dependencies, "due_date": "2026-12-01"}
                risk = self.assess(ticket)["risk"]
                self.assertEqual(risk["operational_risk"]["classification"], "Low")
                self.assertTrue(risk["human_review"]["required"])
                self.assertTrue(risk["human_review"]["reasons"])

        blocked_conflict = self.assess({**base, "status": "blocked"})["risk"]
        self.assertEqual(blocked_conflict["operational_risk"]["classification"], "High")
        self.assertTrue(blocked_conflict["human_review"]["required"])
        self.assertIn("blocked", [f["rule"] for f in blocked_conflict["operational_risk"]["findings"]])

    def test_determinism_evidence_client_scoping_and_immutability(self):
        from resolveiq.brief import build_portfolio_brief
        from resolveiq.dashboard import scope_brief

        first = {
            "ticket_id": "SCOPE-A", "client_id": "Client A", "owner": None,
            "status": "blocked", "due_date": "2026-11-15", "dependencies": ["T-4"],
        }
        second = {
            "ticket_id": "SCOPE-B", "client_id": "Client B", "owner": "Owner",
            "status": "open", "due_date": "2026-11-20", "dependencies": [],
        }
        before = copy.deepcopy([first, second])
        assessment_one = self.assess(first)
        assessment_repeat = self.assess(first)
        self.assertEqual(assessment_one, assessment_repeat)
        risk = assessment_one["risk"]
        self.assertEqual(risk["operational_risk"]["classification"], "High")
        self.assertTrue(risk["human_review"]["required"])
        self.assertTrue(risk["operational_actions_require_human_approval"])
        finding = next(f for f in risk["operational_risk"]["findings"] if f["rule"] == "blocked")
        self.assertEqual([e["field"] for e in finding["evidence"]], ["status", "dependencies"])
        self.assertTrue(all(e["provenance"]["evidence"] for e in finding["source_evidence"]))

        assessments = [assessment_one, self.assess(second)]
        brief = build_portfolio_brief(assessments, assessment_date=DAY)
        scoped = scope_brief(brief, "Client A")
        self.assertEqual([c["client_id"] for c in scoped["clients"]], ["Client A"])
        self.assertEqual([e["ticket"]["ticket_id"] for c in scoped["clients"]
                          for section in c["sections"].values() for e in section], ["SCOPE-A"])
        self.assertEqual([first, second], before)


if __name__ == "__main__":
    unittest.main()
