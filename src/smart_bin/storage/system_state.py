from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_STATE = {
    "automatic_mode": False,
    "status": "stopped",
    "last_detected_class": None,
    "last_final_category": None,
    "last_confidence": None,
    "last_warning": None,
    "last_action": "System initialized",
    "last_updated": None,
}


def _timestamp() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def ensure_state_file(state_path: str | Path) -> Path:
    """Create the JSON state file with defaults if missing."""
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        initial_state = {**DEFAULT_STATE, "last_updated": _timestamp()}
        path.write_text(json.dumps(initial_state, indent=2), encoding="utf-8")

    return path


def load_system_state(state_path: str | Path) -> dict:
    """Read the current system state, falling back to defaults if needed."""
    path = ensure_state_file(state_path)

    try:
        raw_state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raw_state = {}

    return {**DEFAULT_STATE, **raw_state}


def save_system_state(state_path: str | Path, state: dict) -> None:
    """Persist system state safely to disk."""
    path = ensure_state_file(state_path)
    payload = {**DEFAULT_STATE, **state, "last_updated": _timestamp()}
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp_path.replace(path)


def update_system_state(state_path: str | Path, **updates) -> dict:
    """Update selected system state fields and return the new state."""
    state = load_system_state(state_path)
    state.update(updates)
    save_system_state(state_path, state)
    return load_system_state(state_path)
