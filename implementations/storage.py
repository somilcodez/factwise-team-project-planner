"""Small JSON-file persistence layer used by the planner services."""
import json
import os
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_DIR = ROOT / "db"
OUT_DIR = ROOT / "out"
_LOCK = threading.RLock()
_COLLECTIONS = ("users", "teams", "boards", "tasks")


def ensure_dirs():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in _COLLECTIONS:
        path = DB_DIR / f"{name}.json"
        if not path.exists():
            path.write_text("[]", encoding="utf-8")


def load(collection):
    if collection not in _COLLECTIONS:
        raise ValueError("Unknown collection")
    ensure_dirs()
    with _LOCK:
        path = DB_DIR / f"{collection}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise RuntimeError(f"Unable to read {collection} storage") from exc
        if not isinstance(data, list):
            raise RuntimeError(f"Stored {collection} data must be a JSON list")
        return data


def save(collection, data):
    if collection not in _COLLECTIONS:
        raise ValueError("Unknown collection")
    ensure_dirs()
    with _LOCK:
        path = DB_DIR / f"{collection}.json"
        temp = path.with_suffix(".json.tmp")
        temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, path)


def next_id(collection, records):
    prefix = {"users": "user", "teams": "team", "boards": "board", "tasks": "task"}[collection]
    used = {r.get("id") for r in records}
    number = 1
    while f"{prefix}_{number:06d}" in used:
        number += 1
    return f"{prefix}_{number:06d}"
