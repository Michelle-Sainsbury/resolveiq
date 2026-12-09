# Vercel preview deployment

ResolveIQ includes a small Vercel adapter for the existing Python assessment and
dashboard APIs. It uses the same standard-library validation, normalization,
risk, and portfolio-reporting functions as the local application. The dashboard
still uses synthetic tickets only. The adapter does not write tickets, save
intake previews, send communications, or approve operational actions.

**Deployment status:** this branch contains deployment support. No Vercel preview
or production deployment has been created or verified. There is no live URL yet.

## Configure a preview

1. In the Vercel dashboard, import `Michelle-Sainsbury/resolveiq` into the
   existing Hobby account. Keep the project root at the repository root and set
   `main` as the production branch. Confirm the project is using the Hobby plan
   and has no paid integrations or add-ons.
2. Enable Vercel's system environment variables and Git previews for
   `feature/vercel-deployment` (or its pull request). The Python functions use
   `VERCEL_URL` and related deployment host values to restrict requests to the
   deployed origin.
3. The synthetic assessment date defaults to `2026-11-04`, matching the checked
   in sample results. If a different explicit date is approved, set the
   non-secret `RESOLVEIQ_ASSESSMENT_DATE` value in the Preview environment using
   `YYYY-MM-DD` format. Invalid dates fail deployment-function initialization.
4. If the site will use a custom domain, add only its hostname to the
   non-secret `RESOLVEIQ_ALLOWED_HOSTS` value, comma-separated. Do not add a
   scheme or path. Do not use a custom domain until the host/origin checks have
   been verified against it.

The adapter requires no API keys, third-party Python packages, database, live
GitHub access, or external service. The static dashboard is served from the
repository's `dashboard/` files. `vercel.json` maps its root assets and excludes
documentation, tests, expected-results data, and presentation media from the
deployment bundle. Those files remain in GitHub.

## Preview verification before any production release

Use only the 20 checked-in synthetic records. Verify the preview URL manually
before sharing it:

- The dashboard and its CSS and JavaScript load without errors.
- The client catalog contains names and settings only.
- Each selected client sees only its own report; the batch review queue stays
  separate.
- T-106 remains **Needs Human Review** with its independent overdue finding.
- JSON and Markdown downloads match the existing Python serializers.
- JSON and CSV intake previews preserve missing values, produce validation and
  risk evidence, and leave the generated brief and source fixture unchanged.
- Invalid dates, malformed input, over-limit bodies, invalid scopes, unknown
  clients, unrecognized hosts, and cross-origin requests are rejected.
- Every output retains `operational_actions_require_human_approval: true`.

The existing local command remains available:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/serve_dashboard.py --date 2026-11-04
```

## Security boundary

The Vercel adapter adds same-origin host checks and preserves the existing input
limit, server-side client scoping, allowlisted local assets, no-store response
headers, content security policy, and in-memory intake preview. It has no login,
session, or role-based authorization. Client selection is not access control.
Use synthetic data only; do not upload client or other confidential records.
Risk classifications are advisory, and all operational actions remain subject
to human approval outside ResolveIQ.

Vercel Hobby has platform quotas and limits. Keep the preview within the account's
included usage and check the account's current usage before enabling a public
production alias. This project has not been load-tested or approved for
production use.
