"""Vercel function for read-only in-memory synthetic intake previews."""
from resolveiq.vercel_adapter import make_vercel_handler

handler = make_vercel_handler()
