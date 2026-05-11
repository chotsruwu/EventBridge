"""Repo layout: locally backend/ and frontend/ share a parent; in Docker both live under /app."""

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
_next_to_backend = BACKEND_DIR / "frontend"
FRONTEND_DIR = _next_to_backend if _next_to_backend.is_dir() else PROJECT_ROOT / "frontend"
