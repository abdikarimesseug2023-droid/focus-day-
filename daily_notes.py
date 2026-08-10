"""Persistent day-by-day notes for Focus Day.

Notes are independent from activity state and are never reset by
activity restarts or schedule rollovers.
"""
import json
import os
import tempfile
from datetime import date
from pathlib import Path

NOTES_FILE = Path(__file__).resolve().parent / "daily_notes.json"


def _load():
    if not NOTES_FILE.exists():
        return {}
    try:
        with NOTES_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save(data):
    NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(
        dir=NOTES_FILE.parent,
        prefix="daily_notes.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        os.replace(tmp, NOTES_FILE)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def today_key():
    return date.today().isoformat()


def get_notes(day=None):
    return _load().get(day or today_key(), "")


def save_notes(text, day=None):
    data = _load()
    data[day or today_key()] = text
    _save(data)