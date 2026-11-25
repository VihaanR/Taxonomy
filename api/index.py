"""Vercel entrypoint: serves the FastAPI app (backend/app/main.py) at /api/*.

The reference data in data/ and the backend packages are bundled via
`functions.includeFiles` in vercel.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402,F401
