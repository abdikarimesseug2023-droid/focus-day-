"""
Independent Focus Timer

This timer has absolutely no dependency on the daily schedule.

It is simply a stopwatch for measuring uninterrupted focus.
"""

from datetime import datetime


class FocusTimer:

    def __init__(self):

        self.started_at = None

        self.elapsed_before = 0

    @property
    def running(self):

        return self.started_at is not None

    def elapsed(self):

        if not self.running:
            return self.elapsed_before

        return self.elapsed_before + int(
            (datetime.now() - self.started_at).total_seconds()
        )

    def start(self):

        if self.running:
            return

        self.started_at = datetime.now()

    def stop(self):

        if not self.running:
            return

        self.elapsed_before = self.elapsed()

        self.started_at = None

    def reset(self):

        self.started_at = None

        self.elapsed_before = 0

    def formatted(self):

        seconds = self.elapsed()

        hours = seconds // 3600

        minutes = (seconds % 3600) // 60

        secs = seconds % 60

        return f"{hours:02}:{minutes:02}:{secs:02}"