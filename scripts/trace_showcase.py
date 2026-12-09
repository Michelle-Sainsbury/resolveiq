"""Observe the real CLI loop for three unchanged synthetic fixture records.

Writes only temporary inputs/reports. Emits JSON Lines for the showcase
recorder at function entry and return boundaries. Optional pacing waits after
actual result returns so an audience can read them; it does not change the
pipeline or any result.
"""

import argparse
import contextlib
import io
import json
import sys
import tempfile
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from resolveiq.brief import build_portfolio_brief
from resolveiq.normalization import assess_normalized_ticket, normalize_json_ticket
from resolveiq.risk import assess_ticket_risk
from resolveiq.validation import validate_ticket
from scripts import run_brief

TICKET_IDS = ("T-106", "T-105", "T-111")


def trace(emit, *, assessment_date="2026-11-04"):
    fixtures = json.loads(run_brief.DEFAULT_TICKETS.read_text(encoding="utf-8"))
    supplied = [next(record for record in fixtures if record["ticket_id"] == ticket_id)
                for ticket_id in TICKET_IDS]
    emit({"stage": "batch", "ticket_ids": list(TICKET_IDS), "date": assessment_date})

    def observe(frame, event, result):
        code = frame.f_code
        parent = frame.f_back.f_code if frame.f_back else None
        if event == "call" and code is normalize_json_ticket.__code__:
            record = frame.f_locals["record"]
            emit({"stage": "normalize", "phase": "start",
                  "ticket_id": record.get("ticket_id", "unknown")})
        elif event == "call" and code is validate_ticket.__code__ and parent is assess_normalized_ticket.__code__:
            ticket = frame.f_locals["ticket"]
            emit({"stage": "validate", "phase": "start", "ticket_id": ticket["ticket_id"]})
        elif event == "call" and code is assess_ticket_risk.__code__:
            ticket = frame.f_locals["ticket"]
            emit({"stage": "risk", "phase": "start", "ticket_id": ticket["ticket_id"]})
        elif event == "call" and code is build_portfolio_brief.__code__:
            emit({"stage": "report", "phase": "start", "ticket_count": len(frame.f_locals["assessments"])})
        elif event != "return" or result is None:
            return
        elif code is normalize_json_ticket.__code__:
            ticket = result["ticket"]
            inspected_fields = ("client_id", "owner", "status", "due_date", "dependencies")
            emit({"stage": "normalize", "ticket_id": result["ticket"]["ticket_id"],
                  "phase": "result",
                  "fields_with_provenance": list(result["field_provenance"]),
                  "field_snapshot": [
                      {"field": name, "present": name in ticket,
                       "value": ticket.get(name),
                       "provenance": result["field_provenance"].get(name)}
                      for name in inspected_fields
                  ]})
        elif code is validate_ticket.__code__ and parent is assess_normalized_ticket.__code__:
            emit({"stage": "validate", "ticket_id": frame.f_locals["ticket"]["ticket_id"],
                  "phase": "result",
                  "issues": result["issues"]})
        elif code is assess_normalized_ticket.__code__:
            risk = result["risk"]
            emit({"stage": "risk", "ticket_id": result["normalized"]["ticket"]["ticket_id"],
                  "phase": "result",
                  "classification": risk["classification"],  # compatibility disposition
                  "operational_risk": risk["operational_risk"],
                  "human_review": risk["human_review"],
                  "findings": risk["findings"],
                  "approval_required": result["operational_actions_require_human_approval"]})
        elif code is build_portfolio_brief.__code__:
            destinations = [
                {"ticket_id": entry["record"]["ticket_id"], "client": client["client_id"]}
                for client in result["clients"]
                for records in client["sections"].values()
                for entry in records
            ] + [
                {"ticket_id": entry["record"]["ticket_id"], "client": None}
                for entry in result["batch_review_queue"]["records"]
            ]
            emit({"stage": "report", "phase": "result", "destinations": destinations,
                  "approval_required": result["operational_actions_require_human_approval"]})

    with tempfile.TemporaryDirectory(prefix="resolveiq-live-trace-") as directory:
        root = Path(directory)
        source = root / "supplied.json"
        source.write_text(json.dumps(supplied), encoding="utf-8")
        previous = sys.getprofile()
        try:
            sys.setprofile(observe)
            with contextlib.redirect_stdout(io.StringIO()):
                status = run_brief.main(["--tickets", str(source), "--date", assessment_date,
                                         "--out", str(root / "reports")])
        finally:
            sys.setprofile(previous)
        if status:
            raise RuntimeError(f"ResolveIQ runner exited with status {status}")
        emit({"stage": "complete"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pace", type=float, default=0, choices=(0, 0.5, 0.75, 1, 1.5, 2, 3, 4, 4.5, 6.5))
    args = parser.parse_args()
    output = sys.stdout

    def emit(event):
        print(json.dumps(event), file=output, flush=True)
        # Hold only after actual function results have returned. Function-entry
        # events pass through immediately so the highlighted stage begins at
        # the real call boundary; no pipeline function is artificially delayed.
        if args.pace and event.get("phase") == "result":
            time.sleep(args.pace)

    trace(emit)


if __name__ == "__main__":
    main()
