"""Vercel function for the synthetic client catalog."""
from resolveiq.vercel_adapter import make_vercel_handler

_BaseHandler = make_vercel_handler()


class handler(_BaseHandler):
    """Static Python runtime entrypoint; behavior comes from the shared adapter."""
    pass
