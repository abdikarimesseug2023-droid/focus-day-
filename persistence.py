"""
Persistence layer for Focus Day.

Only this module reads and writes JSON.

Every other part of the application should treat persistence as a service.
"""

import json
import os
import tempfile
from pathlib import Path


class JsonDayStore:

    def __init__(self, path: Path):

        self.path = path

        self.history_path = path.with_name(
            "focus_day_history.json"
        )

    # ------------------------------------------------------
    # DAY FILE
    # ------------------------------------------------------

    def load(self):

        if not self.path.exists():
            return None

        try:

            with open(self.path, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, dict) else None

        except (OSError, json.JSONDecodeError, TypeError, ValueError):

            return None

    def save(self, payload):

        self._atomic_write(self.path, payload)

    def exists(self):

        return self.path.exists()

    def delete(self):

        if self.path.exists():
            self.path.unlink()

    def backup(self):

        if not self.path.exists():
            return

        backup = self.path.with_suffix(".backup.json")

        backup.write_text(
            self.path.read_text()
        )

    # ------------------------------------------------------
    # HISTORY LEDGER
    #
    # A rolling record of past days, written once each day
    # rolls over. Nothing in the live dashboard depends on
    # this file existing, so a missing or corrupt ledger
    # never blocks the app from starting.
    # ------------------------------------------------------

    def load_history(self):

        if not self.history_path.exists():
            return []

        try:

            with open(self.history_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []

        except (OSError, json.JSONDecodeError, TypeError, ValueError):

            return []

    def append_history(self, entry):

        history = self.load_history()

        history = [
            record
            for record in history
            if record.get("day") != entry.get("day")
        ]

        history.append(entry)

        history.sort(
            key=lambda record: record.get("day", "")
        )

        self._atomic_write(self.history_path, history)

    # ------------------------------------------------------
    # INTERNAL
    # ------------------------------------------------------

    @staticmethod
    def _atomic_write(path: Path, payload):
        """
        Writes to a temp file in the same directory, then
        replaces the target atomically. A crash or power
        loss mid-write can never leave a half-written or
        truncated JSON file behind.
        """

        directory = path.parent

        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        fd, tmp_path = tempfile.mkstemp(
            dir=directory,
            prefix=path.name + ".",
            suffix=".tmp",
        )

        try:

            with os.fdopen(fd, "w", encoding="utf-8") as file:

                json.dump(
                    payload,
                    file,
                    indent=4,
                )

            os.replace(tmp_path, path)

        except Exception:

            if os.path.exists(tmp_path):
                os.remove(tmp_path)

            raise