"""
Persistence layer for Focus Day.

Only this module reads and writes JSON.

Every other part of the application should treat persistence as a service.
"""

import json
from pathlib import Path


class JsonDayStore:

    def __init__(self, path: Path):
        self.path = path

    def load(self):

        if not self.path.exists():
            return None

        try:

            with open(self.path, "r") as file:
                return json.load(file)

        except Exception:

            return None

    def save(self, payload):

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with open(self.path, "w") as file:

            json.dump(
                payload,
                file,
                indent=4,
            )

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