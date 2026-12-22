"""Paths and runtime settings. Everything can be overridden with environment variables."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _path(name: str, default: Path) -> Path:
    return Path(os.environ.get(name, default)).expanduser()


DATA_DIR = _path("PHISHGUARD_DATA_DIR", PROJECT_ROOT / "data")
MODEL_DIR = _path("PHISHGUARD_MODEL_DIR", PROJECT_ROOT / "models")
DB_PATH = _path("PHISHGUARD_DB", PROJECT_ROOT / "instance" / "phishguard.db")

# Host names the web server answers to. Set to "*" only behind a proxy that checks them itself.
ALLOWED_HOSTS = os.environ.get("PHISHGUARD_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

MODEL_FILES = {"en": "content_model.joblib", "tr": "content_model_tr.joblib"}
SCORING_FILE = "scoring.json"
METRICS_FILE = "metrics.json"

MAX_EML_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 200_000
MAX_URLS = 200
RANDOM_SEED = 42
