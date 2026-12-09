"""Shared in-memory processing pipeline for decoded synthetic JSON tickets."""

from datetime import date

from .brief import build_portfolio_brief
from .normalization import normalize_json_ticket, assess_normalized_ticket


def build_brief_from_tickets(records, *, assessment_date):
    """Normalize, validate, assess, and group a decoded ticket list.

    This is the same pipeline used by the CLI and the read-only Vercel demo.
    It does not mutate records or read the clock, environment, or filesystem.
    """
    if type(records) is not list:
        raise TypeError("tickets must be a list of decoded JSON records.")
    if type(assessment_date) is not date:
        raise TypeError("assessment_date must be a datetime.date (not a datetime).")
    assessments = [
        assess_normalized_ticket(normalize_json_ticket(record), assessment_date=assessment_date)
        for record in records
    ]
    return build_portfolio_brief(assessments, assessment_date=assessment_date)
