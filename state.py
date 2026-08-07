"""
Focus Day State Engine

This file is the brain of the application.

UI never stores state.
UI only asks the controller.
"""

from __future__ import annotations

import json

from dataclasses import asdict, dataclass

from datetime import datetime

from pathlib import Path

from typing import Optional

from uuid import uuid4

from persistence import JsonDayStore

from schedule import schedule

from statistics import (
    completion_percent,
    completed_seconds,
    planned_seconds,
)

DATA_FILE = Path(__file__).with_name(
    "focus_day_data.json"
)


# ==========================================================
# ACTIVITY
# ==========================================================


@dataclass
class Activity:

    id: str

    name: str

    planned_start: str

    planned_end: str

    status: str = "planned"

    actual_start: Optional[str] = None

    actual_finish: Optional[str] = None

    active_started_at: Optional[str] = None

    session_kind: Optional[str] = None

    session_base_seconds: int = 0

    actual_seconds: int = 0

    scheduled_seconds: int = 0

    recovery_seconds: int = 0

    delay_minutes: int = 0

    overtime_minutes: int = 0

    planned_minutes: int = 0

    notes: str = ""

    # ------------------------------------------------------

    @property
    def planned_seconds(self):

        if self.planned_minutes:
            return self.planned_minutes * 60

        start = datetime.strptime(
            self.planned_start,
            "%H:%M",
        )

        end = datetime.strptime(
            self.planned_end,
            "%H:%M",
        )

        return int(
            (end - start).total_seconds()
        )

    # ------------------------------------------------------

    @property
    def completion(self):

        if self.planned_seconds == 0:
            return 0

        return min(
            100,
            int(
                self.actual_seconds
                / self.planned_seconds
                * 100
            ),
        )

    # ------------------------------------------------------

    @property
    def missed_seconds(self):

        return max(
            0,
            self.planned_seconds
            - self.actual_seconds,
        )

    # ------------------------------------------------------

    @property
    def running(self):

        return self.status == "running"

    # ------------------------------------------------------

    @property
    def cancelled(self):

        return self.status == "cancelled"

    # ------------------------------------------------------

    @property
    def completed(self):

        return self.status == "completed"

    # ------------------------------------------------------

    def to_dict(self):

        return asdict(self)


# Field names this build of Activity understands. Used to
# filter incoming JSON so that old data files never crash
# on unknown keys, and old fields simply vanish gracefully
# when a schema evolves. This is what should have guarded
# against the earlier "unexpected keyword argument" crash.
_ACTIVITY_FIELDS = set(Activity.__dataclass_fields__.keys())


def _activity_from_dict(item: dict) -> Activity:

    filtered = {
        key: value
        for key, value in item.items()
        if key in _ACTIVITY_FIELDS
    }

    return Activity(**filtered)


# ==========================================================
# DAY CONTROLLER
# ==========================================================


class DayController:

    def __init__(self, storage_path: Path = DATA_FILE):

        self.store = JsonDayStore(storage_path)

        self.day = datetime.now().strftime("%Y-%m-%d")

        self.activities: list[Activity] = []

        self.football_prompted = False

        self._undo_stack: list[str] = []

        self.load()

    # ------------------------------------------------------

    def load(self):

        data = self.store.load()

        if data and data.get("day") == self.day:

            self.activities = [
                _activity_from_dict(item)
                for item in data.get(
                    "activities",
                    [],
                )
            ]

            self.football_prompted = data.get(
                "football_prompted",
                False,
            )

            return

        if data and data.get("day"):

            self._archive_day(data)

        self.activities = [

            Activity(

                id=uuid4().hex,

                name=name,

                planned_start=start,

                planned_end=end,

            )

            for start, end, name in schedule

        ]

        self.football_prompted = False

        self.save()

    # ------------------------------------------------------

    def _archive_day(self, data):
        """
        Preserves a summary of the day that is about to be
        replaced. Best-effort: a history write failure must
        never prevent today's dashboard from loading.
        """

        try:

            activities = [
                _activity_from_dict(item)
                for item in data.get("activities", [])
            ]

            elapsed = lambda activity: activity.actual_seconds

            summary = {
                "day": data.get("day"),
                "football_prompted": data.get(
                    "football_prompted",
                    False,
                ),
                "completion_percent": completion_percent(
                    activities,
                    elapsed,
                ),
                "planned_seconds": planned_seconds(
                    activities
                ),
                "completed_seconds": completed_seconds(
                    activities,
                    elapsed,
                ),
                "activities": [
                    {
                        "name": activity.name,
                        "status": activity.status,
                        "actual_seconds": activity.actual_seconds,
                        "planned_seconds": activity.planned_seconds,
                    }
                    for activity in activities
                ],
            }

            self.store.append_history(summary)

        except Exception:

            pass

    # ------------------------------------------------------

    def history(self):
        """
        Past days, oldest first. Safe to call even if no
        history file exists yet.
        """

        return self.store.load_history()

    # ------------------------------------------------------

    def save(self):

        self.store.save(

            {

                "day": self.day,

                "football_prompted": self.football_prompted,

                "activities": [

                    activity.to_dict()

                    for activity in self.activities

                ],

            }

        )

    # ------------------------------------------------------

    def refresh(self):
        """
        Keeps the day's accountability updated.

        Never edits the schedule.
        Never shifts activities.
        """

        now = datetime.now().strftime("%H:%M")

        changed = False

        for activity in self.activities:

            if activity.cancelled:
                continue

            if (
                activity.status == "planned"
                and now >= activity.planned_end
                and activity.actual_seconds == 0
            ):

                activity.status = "missed"

                changed = True

        if changed:

            self.save()

    # ------------------------------------------------------

    def activity(self, activity_id):

        return next(

            (

                activity

                for activity in self.activities

                if activity.id == activity_id

            ),

            None,

        )

    # ------------------------------------------------------

    def running(self):

        return next(

            (

                activity

                for activity in self.activities

                if activity.running

            ),

            None,

        )

    # ------------------------------------------------------

    def current(self):

        now = datetime.now().strftime("%H:%M")

        return next(

            (

                activity

                for activity in self.activities

                if (
                    not activity.cancelled
                    and activity.planned_start <= now < activity.planned_end
                )

            ),

            None,

        )

    # ------------------------------------------------------

    def next_activity(self):

        now = datetime.now().strftime("%H:%M")

        return next(

            (

                activity

                for activity in self.activities

                if (
                    not activity.cancelled
                    and activity.planned_start > now
                )

            ),

            None,

        )

    # ------------------------------------------------------

    def timeline_activities(self):

        return [

            activity

            for activity in self.activities

            if not activity.cancelled

        ]

    # ------------------------------------------------------

    def cancelled_activities(self):

        return [

            activity

            for activity in self.activities

            if activity.cancelled

        ]

    # ------------------------------------------------------

    def total_planned_seconds(self):

        return planned_seconds(
            self.activities
        )

    # ------------------------------------------------------

    def completed_seconds(self):

        return completed_seconds(
            self.activities,
            self.elapsed_seconds,
        )

    # ------------------------------------------------------

    def daily_completion(self):

        return completion_percent(
            self.activities,
            self.elapsed_seconds,
        )

    # ------------------------------------------------------
    # SESSION ENGINE
    # ------------------------------------------------------

    def start(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None:
            return

        if activity.cancelled:
            return

        self._remember()

        running = self.running()

        if running and running.id != activity.id:

            self.pause(running.id)

        if activity.actual_start is None:

            activity.actual_start = datetime.now().isoformat(
                timespec="seconds"
            )

            scheduled = self._today_time(
                activity.planned_start
            )

            activity.delay_minutes = max(

                0,

                int(
                    (
                        datetime.now()
                        - scheduled
                    ).total_seconds()
                    // 60
                )

            )

        activity.session_base_seconds = activity.actual_seconds

        activity.active_started_at = datetime.now().isoformat(
            timespec="seconds"
        )

        current = self.current()

        if current and current.id == activity.id:

            activity.session_kind = "scheduled"

        else:

            activity.session_kind = "recovery"

        activity.status = "running"

        self.save()

    # ------------------------------------------------------

    def pause(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None:
            return

        if activity.status != "running":
            return

        self._remember()

        self._finish_session(activity)

        activity.status = "planned"

        self.save()

    # ------------------------------------------------------

    def end(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None:
            return

        if activity.status != "running":
            return

        self._remember()

        self._finish_session(activity)

        activity.status = "completed"

        self.save()

    # ------------------------------------------------------

    def skip(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None:
            return

        if activity.cancelled:
            return

        self._remember()

        activity.status = "skipped"

        self.save()

    # ------------------------------------------------------

    def elapsed_seconds(self, activity):

        if (

            activity.running

            and activity.active_started_at

        ):

            return (

                activity.session_base_seconds

                +

                max(

                    0,

                    int(

                        (

                            datetime.now()

                            -

                            datetime.fromisoformat(

                                activity.active_started_at

                            )

                        ).total_seconds()

                    )

                )

            )

        return activity.actual_seconds

    # ------------------------------------------------------

    def remaining_seconds(self, activity):

        if activity.running:

            if activity.session_kind == "scheduled":

                return max(

                    0,

                    int(

                        (

                            self._today_time(
                                activity.planned_end
                            )

                            -

                            datetime.now()

                        ).total_seconds()

                    )

                )

        return max(

            0,

            activity.planned_seconds

            -

            self.elapsed_seconds(activity)

        )

    # ------------------------------------------------------

    def overtime_seconds(self, activity):

        if not activity.running:

            return activity.overtime_minutes * 60

        if activity.session_kind != "scheduled":

            return 0

        return max(

            0,

            int(

                (

                    datetime.now()

                    -

                    self._today_time(
                        activity.planned_end
                    )

                ).total_seconds()

            )

        )

    # ------------------------------------------------------
    # ACTIVITY MANAGEMENT
    # ------------------------------------------------------

    def cancel(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None or activity.cancelled:
            return

        self._remember()

        if activity.running:
            self._finish_session(activity)

        activity.status = "cancelled"

        self.save()

    # ------------------------------------------------------

    def restore(self, activity_id):

        activity = self.activity(activity_id)

        if activity is None:
            return

        if not activity.cancelled:
            return

        self._remember()

        activity.status = "planned"

        self.save()

    # ------------------------------------------------------

    def set_notes(self, activity_id, text):

        activity = self.activity(activity_id)

        if activity is None:
            return

        self._remember()

        activity.notes = text

        self.save()

    # ------------------------------------------------------

    def undo(self):

        if not self._undo_stack:
            return False

        snapshot = json.loads(
            self._undo_stack.pop()
        )

        self.activities = [

            Activity(**item)

            for item in snapshot["activities"]

        ]

        self.football_prompted = snapshot[
            "football_prompted"
        ]

        self.save()

        return True

    # ------------------------------------------------------
    # FOOTBALL DECISION
    # ------------------------------------------------------

    def football_recommendation(self):

        return (
            "Football"
            if self.daily_completion() >= 80
            else "Deep Work"
        )

    # ------------------------------------------------------

    def should_prompt_football(self):

        football = next(

            (

                activity

                for activity in self.activities

                if (

                    activity.name.lower() == "football"

                    and

                    not activity.cancelled

                )

            ),

            None,

        )

        if football is None:
            return False

        return (

            not self.football_prompted

            and

            datetime.now().strftime("%H:%M")

            >=

            football.planned_start

        )

    # ------------------------------------------------------

    def resolve_football(self, play):

        self.football_prompted = True

        if not play:

            football = next(

                (

                    activity

                    for activity in self.activities

                    if activity.name.lower() == "football"

                ),

                None,

            )

            if football:

                self.cancel(football.id)

        self.save()

    # ------------------------------------------------------
    # INTERNAL HELPERS
    # ------------------------------------------------------

    def _finish_session(self, activity):

        total = self.elapsed_seconds(activity)

        gained = max(

            0,

            total - activity.session_base_seconds

        )

        activity.actual_seconds = total

        if activity.session_kind == "scheduled":

            activity.scheduled_seconds += gained

        else:

            activity.recovery_seconds += gained

        activity.actual_finish = datetime.now().isoformat(
            timespec="seconds"
        )

        activity.overtime_minutes = max(

            activity.overtime_minutes,

            max(

                0,

                int(

                    (

                        datetime.now()

                        -

                        self._today_time(
                            activity.planned_end
                        )

                    ).total_seconds()

                    // 60

                ),

            ),

        )

        activity.active_started_at = None

        activity.session_kind = None

    # ------------------------------------------------------

    def _remember(self):

        snapshot = {

            "activities": [

                asdict(activity)

                for activity in self.activities

            ],

            "football_prompted": self.football_prompted,

        }

        self._undo_stack.append(

            json.dumps(snapshot)

        )

        self._undo_stack = self._undo_stack[-20:]

    # ------------------------------------------------------

    @staticmethod
    def _today_time(clock):

        now = datetime.now()

        parsed = datetime.strptime(
            clock,
            "%H:%M",
        )

        return parsed.replace(

            year=now.year,

            month=now.month,

            day=now.day,

        )