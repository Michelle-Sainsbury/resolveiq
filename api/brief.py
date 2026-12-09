"""Vercel function for client-scoped or batch-queue JSON briefs."""
from resolveiq.vercel_adapter import make_vercel_handler

handler = make_vercel_handler()
