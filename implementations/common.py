"""Shared validation and serialization helpers."""
import json
from datetime import datetime, timezone


def parse_request(request):
    if not isinstance(request, str):
        raise TypeError("request must be a JSON string")
    try:
        value = json.loads(request)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("request must contain valid JSON") from exc
    if not isinstance(value, dict):
        raise ValueError("request JSON must be an object")
    return value


def dump(value):
    return json.dumps(value, ensure_ascii=False)


def required(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{key}' is required and must be a non-empty string")
    return value.strip()


def bounded_text(data, key, maximum, *, required_field=True, default=""):
    value = data.get(key, default)
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"'{key}' must be a string")
    value = value.strip()
    if required_field and not value:
        raise ValueError(f"'{key}' is required")
    if len(value) > maximum:
        raise ValueError(f"'{key}' must be at most {maximum} characters")
    return value


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def find_by_id(records, identifier, label):
    for record in records:
        if record.get("id") == identifier:
            return record
    raise ValueError(f"{label} '{identifier}' was not found")
