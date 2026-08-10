"""Persistent day-by-day notes for Focus Day."""

import json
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
    with NOTES_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def today_key():
    return date.today().isoformat()


def get_notes(day=None):
    return _load().get(day or today_key(), "")


def save_notes(text, day=None):
    data = _load()
    data[day or today_key()] = text
    _save(data)