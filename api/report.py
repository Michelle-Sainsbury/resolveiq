"""Vercel function for client-scoped or batch-queue report downloads."""
from resolveiq.vercel_adapter import make_vercel_handler

handler = make_vercel_handler()
