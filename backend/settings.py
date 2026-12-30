"""Deployment configuration. Secrets are supplied by the hosting environment."""
import os

DEMO_MODE = os.getenv("VULNSCOPE_DEMO_MODE", "").lower() == "true"
PROXY_KEY = os.getenv("VULNSCOPE_PROXY_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")

if DEMO_MODE and (len(PROXY_KEY) < 32 or not DATABASE_URL):
    raise RuntimeError("Demo mode requires a separate DATABASE_URL and a strong proxy key")
