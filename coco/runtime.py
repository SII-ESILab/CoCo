"""Paths for user-owned models, logs and caches, independent of the package."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(__file__).resolve().parent / "config"


def runtime_dir() -> Path:
    """Use the checkout for local builds and the working directory for wheels."""
    default = ROOT if (ROOT / "tools/eden/env.sh").is_file() else Path.cwd()
    return Path(os.environ.get("CITYNAV_EDEN_ROOT", default / ".eden")).expanduser().resolve()
