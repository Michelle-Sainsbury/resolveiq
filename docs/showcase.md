# Run the ResolveIQ showcase locally

The showcase is a presentation layer for ResolveIQ's existing synthetic-data
workflow. It does not change how tickets are normalized, validated, classified,
or grouped. It is a localhost demo, not a deployment or an approval system.

From the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/serve_dashboard.py --date 2026-11-04 --port 8788
```

Open <http://127.0.0.1:8788>. Select a client to explore the generated data,
or choose **Play cinematic intro** and then **Launch Showcase**. The tour uses
the existing application views:

1. Preview the original synthetic T-106 record with the existing intake form.
2. Review the missing owner and the validation evidence.
3. Inspect Client A's four operational-risk outcomes and separate review count,
   then return to T-106 in Client B to see High overdue risk alongside the
   independent owner-related review requirement.
4. Read Client B's brief. The video also shows a live execution of the CLI
   pipeline for three original fixture records, with one record routed to
   the batch review queue.
5. Review the approval safeguard and finish on the collaborator credits.

All operational decisions happen outside the application. The approval flag
is a safeguard in the report. There is no decision log, feedback loop, or
automatic ticket update.

Use **Next**, **Previous**, **Pause/Resume**, **Restart**, and **Exit**. The
tour starts paused on intake so you can run the preview. Selecting a scope
directly exits the tour. In reduced-motion mode, the intro stays static until
dismissed and transitions do not animate.

## Browser verification

Start the server with the bundled dataset and date above. Use the same optional
Node, Playwright, and Chrome setup described in the [dashboard guide](dashboard.md#tests).

```sh
DASHBOARD_URL=http://127.0.0.1:8788 \
PLAYWRIGHT_MODULE=/private/tmp/resolveiq-browser-tests/node_modules/playwright \
node tests/showcase_browser.cjs
```

To capture real browser screenshots, set `SHOWCASE_SCREENSHOTS` to an existing
writable directory. Leave it unset to run the checks without saving images.

## Observe the actual processing loop

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/trace_showcase.py --pace 6.5
```

The recorder consumes the JSON Lines emitted by this command. The trace
observes the existing CLI as its normalizer, validator, risk assessor, and
portfolio builder enter and return. A stage is marked complete only after its
real result is returned. Optional pacing pauses after returned results so the
audience can read them; it does not slow function execution or change the
source fixtures, risk rules, or report outputs. Portfolio grouping is one
batch step after all per-ticket assessments. Each risk result exposes the
operational-risk outcome and human-review requirement/reasons separately; the
legacy classification remains only for existing consumers.
