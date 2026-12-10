"""Vercel function for client-scoped or batch-queue report downloads."""
from resolveiq.vercel_adapter import make_vercel_handler

_BaseHandler = make_vercel_handler()


class handler(_BaseHandler):
    """Static Python runtime entrypoint; behavior comes from the shared adapter."""
    pass
