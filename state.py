"""
Focus Day State Engine

This file is the brain of the application.

UI never stores state.
UI only asks the controller.

Session model
-------------

Every activity accumulates time in up to three separate buckets:

  scheduled_seconds  time worked while planned_start <= now < planned_end
  overtime_seconds   time worked past planned_end, as a continuation of
                      a session that began inside the scheduled window
  recovery_seconds   time worked in a session that began after the
                      scheduled window had already closed

The schedule itself is immutable. This engine only records how the
user actually executed it against that fixed schedule.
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
# SESSION MODES
#
# Explicit constants instead of scattering string literals
# throughout the project.
# ==========================================================

SESSION_SCHEDULED = "scheduled"

SESSION_OVERTIME = "overtime"

SESSION_RECOVERY = "recovery"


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

    actual_seconds: int = 0

    scheduled_seconds: int = 0

    overtime_seconds: int = 0

    recovery_seconds: int = 0

    delay_minutes: int = 0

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


# Field names this build of Activity understands. Used to filter
# incoming JSON so that old data files never crash on unknown or
# retired keys, and new fields simply default in gracefully.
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
                        "scheduled_seconds": activity.scheduled_seconds,
                        "overtime_seconds": activity.overtime_seconds,
                        "recovery_seconds": activity.recovery_seconds,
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

        changed = self._settle_running_sessions()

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

    def _settle_running_sessions(self):
        """
        A session that began inside its scheduled window keeps
        running uninterrupted past planned_end, but the moment
        the clock crosses that boundary, further time belongs to
        overtime rather than scheduled. This commits the
        scheduled portion accrued so far and flips the session
        into SESSION_OVERTIME, without stopping the timer.
        """

        changed = False

        now = datetime.now()

        for activity in self.activities:

            if not activity.running:
                continue

            if activity.session_kind != SESSION_SCHEDULED:
                continue

            if not activity.active_started_at:
                continue

            planned_end_dt = self._today_time(
                activity.planned_end
            )

            if now < planned_end_dt:
                continue

            started = datetime.fromisoformat(
                activity.active_started_at
            )

            gained = max(
                0,
                int(
                    (planned_end_dt - started).total_seconds()
                ),
            )

            activity.scheduled_seconds += gained

            activity.actual_seconds = (
                activity.scheduled_seconds
                + activity.overtime_seconds
                + activity.recovery_seconds
            )

            activity.session_kind = SESSION_OVERTIME

            activity.active_started_at = planned_end_dt.isoformat(
                timespec="seconds"
            )

            changed = True

        return changed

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
        """
        The activity whose scheduled window is live right now,
        regardless of whether it has been started.
        """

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

    def focus_activity(self):
        """
        Chooses which activity the Mission card should display.

        Priority:

        1. Whatever is actively running (covers live overtime
           and live recovery sessions too).
        2. Whatever activity's scheduled window is live right
           now (Start Session, not yet pressed).
        3. The next upcoming activity, shown ahead of time with
           Start disabled until its window opens.
        4. The most recently closed, unresolved activity —
           available to pick up as a Recovery Session.
        """

        running = self.running()

        if running:
            return running

        current = self.current()

        if current:
            return current

        upcoming = self.next_activity()

        if upcoming:
            return upcoming

        now = datetime.now().strftime("%H:%M")

        candidates = [
            activity
            for activity in self.activities
            if (
                not activity.cancelled
                and activity.status in ("planned", "missed")
                and activity.planned_end <= now
            )
        ]

        if candidates:

            return max(
                candidates,
                key=lambda activity: activity.planned_end,
            )

        return None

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

    def time_breakdown(self, activity):
        """
        Returns (scheduled_seconds, overtime_seconds, recovery_seconds)
        for an activity, including any not-yet-committed time from a
        session that is currently running. Drives the timeline's
        segmented progress bar. The three values always sum to the
        activity's total logged time.
        """

        scheduled = activity.scheduled_seconds

        overtime = activity.overtime_seconds

        recovery = activity.recovery_seconds

        if activity.running and activity.active_started_at:

            started = datetime.fromisoformat(
                activity.active_started_at
            )

            now = datetime.now()

            if activity.session_kind == SESSION_SCHEDULED:

                planned_end_dt = self._today_time(
                    activity.planned_end
                )

                scheduled += max(
                    0,
                    int(
                        (min(now, planned_end_dt) - started).total_seconds()
                    ),
                )

                overtime += max(
                    0,
                    int(
                        (now - max(started, planned_end_dt)).total_seconds()
                    ),
                )

            elif activity.session_kind == SESSION_OVERTIME:

                overtime += max(
                    0,
                    int((now - started).total_seconds()),
                )

            elif activity.session_kind == SESSION_RECOVERY:

                recovery += max(
                    0,
                    int((now - started).total_seconds()),
                )

        return scheduled, overtime, recovery

    # ------------------------------------------------------

    def live_completion_percent(self, activity):
        """
        How much of the activity's planned duration has been
        completed, live: (scheduled + overtime + recovery) /
        planned_duration, including whatever session is currently
        running. This is the single source of truth for every
        progress bar/percentage in the UI - it never falls back to
        counting sessions, only actual worked time against the plan.
        Clamped to 100 so the bar stops filling once the planned
        duration is met, even though time keeps accumulating for
        statistics elsewhere.
        """

        if activity.planned_seconds == 0:
            return 0

        scheduled, overtime, recovery = self.time_breakdown(activity)

        completed_time = scheduled + overtime + recovery

        return min(
            100,
            int(completed_time / activity.planned_seconds * 100),
        )

    # ------------------------------------------------------

    def is_recovery_session(self, activity):
        """
        True while activity is actively running a recovery session
        - i.e. work being logged after its scheduled window already
        closed. Drives the "Recovered" vs "Complete" progress
        wording while a session is in progress.
        """

        return bool(
            activity.running
            and activity.session_kind == SESSION_RECOVERY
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

        if activity.running:
            return

        now = datetime.now()

        now_clock = now.strftime("%H:%M")

        if now_clock < activity.planned_start:
            # Activities may never begin before their scheduled
            # window opens. No workaround.
            return

        self._remember()

        running = self.running()

        if running and running.id != activity.id:

            self.pause(running.id)

        if activity.actual_start is None:

            activity.actual_start = now.isoformat(
                timespec="seconds"
            )

            scheduled = self._today_time(
                activity.planned_start
            )

            activity.delay_minutes = max(

                0,

                int(
                    (now - scheduled).total_seconds() // 60
                ),

            )

        activity.active_started_at = now.isoformat(
            timespec="seconds"
        )

        if now_clock < activity.planned_end:

            activity.session_kind = SESSION_SCHEDULED

        else:

            activity.session_kind = SESSION_RECOVERY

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

        # Capture which kind of session is being closed out *before*
        # _finish_session clears it - that tells us whether this
        # activity is being completed on schedule or recovered late.
        finishing_kind = activity.session_kind

        self._finish_session(activity)

        activity.status = (
            "recovered"
            if finishing_kind == SESSION_RECOVERY
            else "completed"
        )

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

        total = (
            activity.scheduled_seconds
            + activity.overtime_seconds
            + activity.recovery_seconds
        )

        if activity.running and activity.active_started_at:

            started = datetime.fromisoformat(
                activity.active_started_at
            )

            total += max(
                0,
                int(
                    (datetime.now() - started).total_seconds()
                ),
            )

        return total

    # ------------------------------------------------------

    def remaining_seconds(self, activity):

        if activity.running and activity.session_kind == SESSION_SCHEDULED:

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
        """
        Total overtime for this activity, including whatever is
        accruing live right now if a SESSION_OVERTIME session is
        currently running. Used both for the "+N min overtime"
        indicator and the Mission Advisor's lag message.
        """

        total = activity.overtime_seconds

        if activity.running and activity.session_kind == SESSION_OVERTIME and activity.active_started_at:

            started = datetime.fromisoformat(
                activity.active_started_at
            )

            total += max(
                0,
                int(
                    (datetime.now() - started).total_seconds()
                ),
            )

        return total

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

    def restart(self, activity_id):
        """
        Wipes today's progress for a single activity and returns
        it to a fresh, unstarted state. The schedule itself
        (planned_start / planned_end) is untouched.
        """

        activity = self.activity(activity_id)

        if activity is None:
            return

        self._remember()

        activity.status = "planned"

        activity.scheduled_seconds = 0

        activity.overtime_seconds = 0

        activity.recovery_seconds = 0

        activity.actual_start = None

        activity.actual_finish = None

        activity.active_started_at = None

        activity.session_kind = None

        activity.actual_seconds = 0

        activity.delay_minutes = 0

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

            _activity_from_dict(item)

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
        """
        Commits whatever is left of the currently running session
        into the correct bucket. Defensively re-clips a
        SESSION_SCHEDULED session against planned_end in case the
        boundary hasn't been settled by _settle_running_sessions
        yet on this exact tick, so pausing/ending precisely at
        the boundary still splits correctly.
        """

        started = (
            datetime.fromisoformat(activity.active_started_at)
            if activity.active_started_at
            else datetime.now()
        )

        now = datetime.now()

        if activity.session_kind == SESSION_SCHEDULED:

            planned_end_dt = self._today_time(
                activity.planned_end
            )

            scheduled_gained = max(
                0,
                int(
                    (min(now, planned_end_dt) - started).total_seconds()
                ),
            )

            overtime_gained = max(
                0,
                int(
                    (now - max(started, planned_end_dt)).total_seconds()
                ),
            )

            activity.scheduled_seconds += scheduled_gained

            activity.overtime_seconds += overtime_gained

        elif activity.session_kind == SESSION_OVERTIME:

            activity.overtime_seconds += max(
                0,
                int((now - started).total_seconds()),
            )

        elif activity.session_kind == SESSION_RECOVERY:

            activity.recovery_seconds += max(
                0,
                int((now - started).total_seconds()),
            )

        activity.actual_seconds = (
            activity.scheduled_seconds
            + activity.overtime_seconds
            + activity.recovery_seconds
        )

        activity.actual_finish = now.isoformat(
            timespec="seconds"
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