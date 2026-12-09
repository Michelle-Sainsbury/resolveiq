import json
import unittest
from datetime import date

from resolveiq import assess_normalized_ticket, normalize_json_ticket
from scripts import run_brief, trace_showcase


class ShowcaseTraceTests(unittest.TestCase):
    def test_trace_observes_order_evidence_and_real_destinations(self):
        fixture = run_brief.DEFAULT_TICKETS
        before = fixture.read_bytes()
        records = {record["ticket_id"]: record for record in json.loads(before)}
        events = []
        trace_showcase.trace(events.append)
        self.assertEqual(events[0]["ticket_ids"], list(trace_showcase.TICKET_IDS))
        for ticket_id in trace_showcase.TICKET_IDS:
            stages = [e for e in events if e.get("ticket_id") == ticket_id]
            self.assertEqual([(e["stage"], e["phase"]) for e in stages], [
                ("normalize", "start"), ("normalize", "result"),
                ("validate", "start"), ("validate", "result"),
                ("risk", "start"), ("risk", "result"),
            ])
            actual = assess_normalized_ticket(normalize_json_ticket(records[ticket_id]),
                                              assessment_date=date(2026, 11, 4))
            self.assertEqual(stages[3]["issues"], actual["validation"]["issues"])
            self.assertEqual(stages[5]["classification"], actual["risk"]["classification"])
            self.assertEqual(stages[5]["operational_risk"], actual["risk"]["operational_risk"])
            self.assertEqual(stages[5]["human_review"], actual["risk"]["human_review"])
            self.assertEqual(stages[5]["findings"], actual["risk"]["findings"])
            self.assertTrue(stages[5]["approval_required"])
        t106 = next(e for e in events if e.get("ticket_id") == "T-106" and e.get("stage") == "risk" and e.get("phase") == "result")
        self.assertEqual(t106["operational_risk"]["classification"], "High")
        self.assertTrue(t106["human_review"]["required"])
        self.assertEqual([r["field"] for r in t106["human_review"]["reasons"]], ["owner"])
        report_events = [e for e in events if e["stage"] == "report"]
        self.assertEqual([(e["phase"]) for e in report_events], ["start", "result"])
        self.assertEqual(report_events[0]["ticket_count"], 3)
        self.assertEqual({e["ticket_id"]: e["client"] for e in report_events[1]["destinations"]},
                         {"T-106": "Client B", "T-105": "Client B", "T-111": None})
        self.assertTrue(report_events[1]["approval_required"])
        self.assertEqual(events[-1], {"stage": "complete"})
        self.assertEqual(fixture.read_bytes(), before)
