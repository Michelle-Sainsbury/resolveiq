# Retrospective classification evaluation and rule conformance

**Run date:** December 9, 2026  
**Assessment reference date:** November 16, 2026  
**Approaching-deadline window:** 3 calendar days  
**Inputs:** 12 recovered Round 1 evaluation tickets and 8 Round 2 tickets reused from the synthetic development fixtures

## What these results mean

The historical human evaluation remains **12/20 agreement (60%)**. Round 1,
which used 12 separate evaluation tickets, was **4/12 (33.3%)**. Round 2, which
reused eight development fixtures, was **8/8 (100%)**. Before the authorized
human correction of T-104 from Medium to Low, the overall result was 11/20
(55%). The reviewer made that correction after recognizing that December 15 is
29 days after the November 16 reference date. The corrected human label and its
history are preserved here.

These are agreement rates, not accuracy. This was a small teammate evaluation,
not external validation or an independently established ground-truth study.
Round 2 is not unseen data. Automated rule-conformance tests verify specified
behavior; they do not establish that those rules match human judgment or improve
classification accuracy.

The retrospective replay ran the original records through the current
normalization and assessment functions in memory with the reference date and
deadline window above. It reproduced the historical compatibility-label
agreement counts. It did not change the rules, human labels, fixtures, or source
records, and it did not create a separate evaluation dataset. The Round 1 input
records are also represented as regression cases in
[`tests/test_classification_dimensions.py`](../tests/test_classification_dimensions.py).
Round 2 source records remain in [`data/tickets/tickets.json`](../data/tickets/tickets.json).

## Twenty-ticket retrospective results

The human reference is the historical single label. The current application
reports operational risk and human review separately. `Legacy result` is the
compatibility `classification` field, which remains **Needs Human Review** when
the separate review flag is true. “Historical match” compares that compatibility
field to the original single label; it is not a score for the two new dimensions.

| Ticket | Human label | Operational risk | Review required | Legacy result | Historical match |
|---|---|---|:---:|---|:---:|
| E-201 | Medium | Medium | No | Medium | Yes |
| E-202 | High | High | No | High | Yes |
| E-203 | Needs Human Review | High | Yes | Needs Human Review | Yes |
| E-204 | High | Medium | No | Medium | No |
| E-205 | Needs Human Review | Low | No | Low | No |
| E-206 | Needs Human Review | High | No | High | No |
| E-207 | Medium | Low | Yes | Needs Human Review | No |
| E-208 | Low | Low | Yes | Needs Human Review | No |
| E-209 | Medium | Medium | Yes | Needs Human Review | No |
| E-210 | Needs Human Review | High | Yes | Needs Human Review | Yes |
| E-211 | Needs Human Review | Low | No | Low | No |
| E-212 | Medium | Undetermined | Yes | Needs Human Review | No |
| T-101 | High | High | No | High | Yes |
| T-102 | Needs Human Review | Undetermined | Yes | Needs Human Review | Yes |
| T-103 | Low | Low | No | Low | Yes |
| T-104 | Low (corrected) | Low | No | Low | Yes |
| T-105 | Low | Low | No | Low | Yes |
| T-106 | Needs Human Review | High | Yes | Needs Human Review | Yes |
| T-107 | High | High | No | High | Yes |
| T-108 | High | High | No | High | Yes |

The one-label historical comparison therefore remains 12/20, with the original
round breakdown above. The historical human labels do not include a separately
adjudicated operational-risk class and review-required flag for each ticket.
Consequently, this table cannot establish a valid new two-dimension agreement
rate or a human-review confusion matrix. In particular, a historical human
label of Needs Human Review may have meant “needs operational attention,” not
the current, narrower data-quality review condition.

## The eight historical disagreements under the current dimensions

The earlier PRD comparison recorded these application labels: E-204 Medium,
E-205 Low, E-206 High, E-207 Needs Human Review, E-208 Needs Human Review,
E-209 Needs Human Review, E-211 Low, and E-212 Needs Human Review. The current
dimension outputs below explain those legacy labels; the available records do
not contain the reviewer’s rationale for these cases.

| Ticket | Current result | Interpretation |
|---|---|---|
| E-204 | Medium; no review | Due one day after the assessment date. The configured rule assigns Medium inside the three-day window; High requires a supported blocked or overdue finding. The human High label reflects a different severity judgment, not an implementation defect established by the record. |
| E-205 | Low; no review | Completed status is Low and deadline rules do not apply. Whether a completed ticket with a past due date should be reviewed is a policy question not encoded by the current rules. |
| E-206 | High; no review | The complete, active ticket is overdue. The human Needs Human Review label has no recorded data-quality reason; it may have represented operational attention. |
| E-207 | Low; review | A self-dependency is contradictory and requires review. Its due date is outside the approaching window, so no elevated operational-risk rule is supported. The human Medium label may reflect a different interpretation of the dependency; no rationale is available. |
| E-208 | Low; review | A repeated dependency ID is flagged for review; the deadline supports Low. The human Low label may describe operational risk, while the application separately identifies a data-quality issue. |
| E-209 | Medium; review | The two-day deadline supports Medium while missing `client_id` independently requires review. This is the clearest case where the legacy one-label result obscured two simultaneous outcomes. |
| E-211 | Low; no review | Cancelled status is Low under the implemented rules. Whether cancellation alone requires review has not been specified. |
| E-212 | Undetermined; review | `2026/11/20` is malformed under the required `YYYY-MM-DD` format. The system does not repair it or infer a deadline. Even interpreting it as November 20 would put it four days away, outside the three-day window. The historical Medium label may reflect different date or threshold interpretation; its rationale is unavailable. |

The disagreements are consistent with a mixture of the former single-label
taxonomy, policy gaps, and differences in interpretation. The available record
does not establish a software execution defect in these cases. It also does not
prove that any human label was correct. Preserve the original 60% and 33.3%
baselines; do not describe the revised presentation as an accuracy improvement.

## Automated rule-conformance results

The final local regression run reported:

| Suite | Result |
|---|---:|
| Python `unittest` | **157 passed, 0 failed, 0 errors, 0 skipped** |
| Dashboard browser checks | **33 passed, 0 failed, no page errors** |
| Showcase browser checks | **7 passed, no browser errors** |

Additional synthetic cases exercised the three-day and four-day boundaries,
overdue and blocked tickets, completed and cancelled tickets, missing owners,
malformed dates, self/duplicate/empty dependency contradictions, and overlapping
operational findings with human review. The checks also covered explicit
evidence/provenance, deterministic output, client scoping, unchanged inputs, and
the always-required human approval flag. These are regression checks against the
current deterministic contract, not additional human evaluations.

## Known limitations

- **T-103 client-description conflict:** the structured client ID is not compared
  with client names mentioned in free text.
- **Dependency verification:** references are not checked for existence,
  completion, or causal responsibility for a blocker. A blocked status supports
  High without claiming that a particular dependency caused it.
- **Inactivity:** fourteen-day inactivity monitoring is outside this workflow
  and remains part of the separate Cycle 2 path.
- **Incomplete or contradictory information:** supported risk findings are
  retained, but missing or malformed operational evidence can leave operational
  risk Undetermined. The review flag indicates a data-quality concern; it is not
  itself an operational-risk class.
- **Evaluation materials:** the historical output table is not a complete
  original run log, and per-ticket human reasoning is unavailable except for the
  T-104 correction note. No new manual classifications were collected.
- **Scope:** all records were synthetic. The results do not establish production
  accuracy, external validity, user usability, or time savings.
