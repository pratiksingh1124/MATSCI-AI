"""Run the optional ALIGNN inference worker without changing the app runtime."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKER_PYTHON = PROJECT_ROOT / ".venv-predictor312" / "Scripts" / "python.exe"
WORKER_SCRIPT = Path(__file__).with_name("alignn_worker.py")


def worker_status() -> str | None:
    if not WORKER_PYTHON.is_file():
        return "The isolated Python 3.12 predictor environment is not installed. Follow the Structural predictor setup in README.md."
    return None


def predict_structure(material_id: str, api_key: str) -> dict[str, Any]:
    if worker_status():
        raise RuntimeError(worker_status())
    env = os.environ.copy()
    env["MP_API_KEY"] = api_key
    completed = subprocess.run(
        [str(WORKER_PYTHON), str(WORKER_SCRIPT), material_id],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    lines = [line for line in completed.stdout.splitlines() if line.strip().startswith("{")]
    payload = json.loads(lines[-1]) if lines else {}
    if completed.returncode or payload.get("error"):
        raise RuntimeError(payload.get("error", "Structural inference failed; no prediction was returned."))
    return payload
