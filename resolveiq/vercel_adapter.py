"""Vercel entrypoint support for the synthetic, read-only dashboard."""

import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from .dashboard import check_brief, parse_date
from .pipeline import build_brief_from_tickets
from scripts.serve_dashboard import make_handler

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ASSESSMENT_DATE = "2026-11-04"


def deployment_hosts(environ=None):
    """Return only configured Vercel and explicitly allowed deployment hosts."""
    env = os.environ if environ is None else environ
    candidates = [
        env.get("VERCEL_URL", ""),
        env.get("VERCEL_BRANCH_URL", ""),
        env.get("VERCEL_PROJECT_PRODUCTION_URL", ""),
        *env.get("RESOLVEIQ_ALLOWED_HOSTS", "").split(","),
    ]
    hosts = set()
    for candidate in candidates:
        value = candidate.strip()
        if not value:
            continue
        parsed = urlsplit(value if "://" in value else "//" + value)
        if (parsed.scheme not in ("", "https") or not parsed.hostname or parsed.path
                or parsed.query or parsed.fragment or parsed.username or parsed.password):
            raise ValueError("Deployment host entries must contain hostnames only.")
        hosts.add(parsed.netloc.lower())
    if not hosts:
        raise ValueError("Vercel must provide a deployment URL or RESOLVEIQ_ALLOWED_HOSTS.")
    return frozenset(hosts)


def make_vercel_handler(*, root=ROOT, environ=None):
    """Create the documented top-level BaseHTTPRequestHandler for Vercel."""
    env = os.environ if environ is None else environ
    assessment_date = parse_date(env.get("RESOLVEIQ_ASSESSMENT_DATE", DEFAULT_ASSESSMENT_DATE))
    tickets_path = Path(root) / "data" / "tickets" / "tickets.json"
    tickets = json.loads(tickets_path.read_text(encoding="utf-8"))
    brief = check_brief(build_brief_from_tickets(tickets, assessment_date=assessment_date))
    return make_handler(brief, allowed_hosts=deployment_hosts(env))
