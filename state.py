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

from dataclasses import asdict, dataclass, field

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

    # Added-activity recurrence:
    # Empty list = not a recurring added activity (the fixed daily
    # schedule items fall into this case — they're recreated every day
    # regardless of this field).
    # Non-empty list = weekday numbers this added activity occurs on,
    # using Python's datetime.weekday() convention: Monday=0 .. Sunday=6.
    # All 7 values present means "every day".
    recurrence_weekdays: list[int] = field(default_factory=list)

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



def _activity_from_dict(item: dict) -> Optional[Activity]:
    """Safely restore one activity from persisted JSON.

    Unknown fields are ignored for backward compatibility (this includes
    the retired recurrence_days / recurrence_start_date fields from the
    old N-days recurrence system — they're silently dropped). Invalid
    records are rejected instead of crashing application startup.
    """
    if not isinstance(item, dict):
        return None

    required = {"id", "name", "planned_start", "planned_end"}
    if not required.issubset(item):
        return None

    try:
        start = datetime.strptime(str(item["planned_start"]), "%H:%M")
        end = datetime.strptime(str(item["planned_end"]), "%H:%M")
        if end <= start:
            return None

        filtered = {
            key: value
            for key, value in item.items()
            if key in _ACTIVITY_FIELDS
        }

        # Sanitize recurrence_weekdays defensively — old data files won't
        # have it at all, and it should never crash startup if malformed.
        weekdays = filtered.get("recurrence_weekdays")
        if isinstance(weekdays, list):
            filtered["recurrence_weekdays"] = sorted({
                day for day in weekdays
                if isinstance(day, int) and 0 <= day <= 6
            })
        else:
            filtered["recurrence_weekdays"] = []

        return Activity(**filtered)
    except (TypeError, ValueError):
        return None


# ==========================================================
# DAY CONTROLLER
# ==========================================================


class DayController:

    last_add_activity_error = ""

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
        """Reconcile live time, day boundaries, and missed activities."""
        if self._rollover_if_needed():
            return

        changed = self._settle_running_sessions()
        now = datetime.now()

        for activity in self.activities:
            if activity.cancelled or activity.running:
                continue

            if activity.actual_seconds >= activity.planned_seconds and activity.status == "planned":
                activity.status = "completed"
                changed = True
                continue

            end_dt = self._time_for_date(activity.planned_end, now.date())

            if now >= end_dt and activity.status in {"planned", "skipped"}:
                activity.status = "missed"
                changed = True

        if changed:
            self.save()


    def _rollover_if_needed(self):
        """Archive the old day and load a fresh immutable schedule at midnight."""
        current_day = datetime.now().strftime("%Y-%m-%d")

        if current_day == self.day:
            return False

        self._commit_running_sessions()

        old_activities = list(self.activities)

        old_data = {
            "day": self.day,
            "football_prompted": self.football_prompted,
            "activities": [activity.to_dict() for activity in old_activities],
        }
        self._archive_day(old_data)

        self.day = current_day

        # Start every new day with the normal fixed schedule.
        self.activities = [
            Activity(
                id=uuid4().hex,
                name=name,
                planned_start=start,
                planned_end=end,
            )
            for start, end, name in schedule
        ]

        # Carry forward only activities that were explicitly added with a
        # set of recurrence weekdays, and only onto days that match one
        # of those weekdays. Each day receives a fresh Activity instance
        # so today's execution can never make tomorrow complete, and the
        # activity recurs indefinitely on its selected weekdays.
        current_date = datetime.strptime(current_day, "%Y-%m-%d").date()
        current_weekday = current_date.weekday()  # Monday=0 .. Sunday=6

        for previous in old_activities:
            weekdays = getattr(previous, "recurrence_weekdays", None) or []

            if not weekdays:
                continue

            if current_weekday not in weekdays:
                continue

            # A recurring activity that was deleted is absent from
            # old_activities, so it naturally stops forever.
            self.activities.append(
                Activity(
                    id=uuid4().hex,
                    name=previous.name,
                    planned_start=previous.planned_start,
                    planned_end=previous.planned_end,
                    recurrence_weekdays=list(weekdays),
                )
            )
        self.football_prompted = False
        self._undo_stack.clear()
        self.save()
        return True

    def _commit_running_sessions(self):
            """Commit all live sessions before a day rollover."""
            changed = False
            now = datetime.now()

            for activity in self.activities:
                if not activity.running or not activity.active_started_at:
                    continue

                finishing_kind = activity.session_kind
                self._finish_session(activity, now=now)
                activity.status = (
                    "recovered"
                    if finishing_kind == SESSION_RECOVERY
                    else "completed"
                )
                changed = True

            if changed:
                self.save()

            return changed

    def _settle_running_sessions(self):
        """Cross planned_end without stopping a continuous session."""
        changed = False
        now = datetime.now()

        for activity in self.activities:
            if (
                not activity.running
                or activity.session_kind != SESSION_SCHEDULED
                or not activity.active_started_at
            ):
                continue

            started = datetime.fromisoformat(activity.active_started_at)
            planned_end_dt = self._time_for_date(activity.planned_end, started.date())

            if now < planned_end_dt:
                continue

            gained = max(0, int((planned_end_dt - started).total_seconds()))
            activity.scheduled_seconds += gained
            activity.actual_seconds = (
                activity.scheduled_seconds
                + activity.overtime_seconds
                + activity.recovery_seconds
            )
            activity.session_kind = SESSION_OVERTIME
            activity.active_started_at = planned_end_dt.isoformat(timespec="seconds")
            changed = True

        return changed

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
        """Return only the activity whose scheduled window contains now."""
        now = datetime.now()
        clock = now.strftime("%H:%M")
        candidates = [
            activity
            for activity in self.activities
            if (
                not activity.cancelled
                and activity.planned_start <= clock < activity.planned_end
            )
        ]
        return min(candidates, key=lambda a: a.planned_start, default=None)

    def next_activity(self):
        """Return the earliest non-cancelled activity that starts in the future."""
        now = datetime.now()
        candidates = []

        for activity in self.activities:
            if activity.cancelled:
                continue
            start_dt = self._time_for_date(activity.planned_start, now.date())
            if start_dt > now:
                candidates.append((start_dt, activity))

        return min(candidates, key=lambda item: item[0])[1] if candidates else None

    def focus_activity(self):
        """
        Return only the activity that is relevant to NOW.

        Upcoming activities belong to the Next Activity card.
        Past activities belong to the timeline/recovery system.
        If nothing is currently happening, Mission Control shows
        Free Time.
        """

        # A running activity always remains the current mission,
        # including overtime and recovery sessions.
        running = self.running()

        if running:
            return running

        # If the clock is inside a scheduled activity window,
        # that activity is the current mission.
        return self.current()

    # ------------------------------------------------------

    def timeline_activities(self):

        return sorted(
            (
                activity
                for activity in self.activities
                if not activity.cancelled
            ),
            key=lambda activity: (
                datetime.strptime(activity.planned_start, "%H:%M"),
                datetime.strptime(activity.planned_end, "%H:%M"),
            ),
        )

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
        """Start a legal scheduled or recovery session."""
        self._rollover_if_needed()

        activity = self.activity(activity_id)

        if (
            activity is None
            or activity.cancelled
            or activity.running
            or activity.status in {"completed", "recovered"}
        ):
            return False

        now = datetime.now()
        start_dt = self._time_for_date(activity.planned_start, now.date())
        end_dt = self._time_for_date(activity.planned_end, now.date())

        # Discipline rule: never start before the scheduled window.
        if now < start_dt:
            return False

        self._remember()

        running = self.running()
        if running and running.id != activity.id:
            finishing_kind = running.session_kind
            self._finish_session(running)
            running.status = (
                "recovered"
                if finishing_kind == SESSION_RECOVERY
                else "completed"
            )

        if activity.actual_start is None:
            activity.actual_start = now.isoformat(timespec="seconds")
            activity.delay_minutes = max(
                0,
                int((now - start_dt).total_seconds() // 60),
            )

        activity.active_started_at = now.isoformat(timespec="seconds")
        activity.session_kind = SESSION_SCHEDULED if now < end_dt else SESSION_RECOVERY
        activity.status = "running"

        self.save()
        return True

    def pause(self, activity_id):
        """Pause a session without changing the planned schedule."""
        self._rollover_if_needed()
        activity = self.activity(activity_id)

        if activity is None or not activity.running:
            return False

        self._remember()
        finishing_kind = activity.session_kind
        self._finish_session(activity)

        if activity.actual_seconds >= activity.planned_seconds:
            activity.status = (
                "recovered" if finishing_kind == SESSION_RECOVERY else "completed"
            )
        elif finishing_kind == SESSION_RECOVERY:
            activity.status = "missed"
        else:
            activity.status = "planned"

        self.save()
        return True

    def end(self, activity_id):
        """End the current session and classify it by execution mode."""
        self._rollover_if_needed()
        activity = self.activity(activity_id)

        if activity is None or not activity.running:
            return False

        self._remember()
        finishing_kind = activity.session_kind
        self._finish_session(activity)

        activity.status = (
            "recovered" if finishing_kind == SESSION_RECOVERY else "completed"
        )

        self.save()
        return True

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

    def add_activity(self, name, planned_start, planned_end, recurrence_weekdays=None):
        """
        Add a recurring activity to today's timeline.

        The original fixed schedule remains untouched. recurrence_weekdays
        is a list of weekday numbers (Monday=0 .. Sunday=6) the activity
        occurs on; it must contain at least one day. Added activities are
        persisted in today's activity list and participate in the same
        current/next/timeline logic as scheduled activities, and are
        recreated automatically on each future date that matches one of
        the selected weekdays (see _rollover_if_needed).

        Overlap protection is weekday-aware: this activity is only
        compared against other activities that share at least one
        selected weekday with it. Two activities at the same clock time
        on different weekdays (e.g. Monday 14:00-15:00 and Wednesday
        14:00-15:00) do not conflict.
        """
        self._rollover_if_needed()

        self.last_add_activity_error = ""

        name = (name or "").strip()
        if not name:
            self.last_add_activity_error = "Enter an activity name."
            return False

        try:
            start_dt = datetime.strptime(planned_start, "%H:%M")
            end_dt = datetime.strptime(planned_end, "%H:%M")
        except ValueError:
            self.last_add_activity_error = "Use 24-hour time, e.g. 14:30."
            return False

        if end_dt <= start_dt:
            self.last_add_activity_error = "End time must be after start time."
            return False

        weekdays = sorted({
            day for day in (recurrence_weekdays or [])
            if isinstance(day, int) and 0 <= day <= 6
        })

        if not weekdays:
            self.last_add_activity_error = "Select at least one day of the week."
            return False

        # Find EVERY conflicting activity so the user gets a precise
        # explanation instead of a generic "overlap" message. Only
        # activities that share at least one selected weekday with the
        # new activity can conflict.
        conflicts = []

        for existing in self.activities:
            if existing.cancelled:
                continue

            existing_weekdays = getattr(existing, "recurrence_weekdays", None) or []

            if existing_weekdays:
                # Added, weekday-scoped activity: only conflicts if it
                # shares a selected weekday with the new activity.
                if not (set(existing_weekdays) & set(weekdays)):
                    continue
            # else: a fixed default-schedule item (or an activity with no
            # recurrence set) runs every day, so it can conflict with any
            # weekday selection — same as before.

            existing_start = datetime.strptime(
                existing.planned_start, "%H:%M"
            )
            existing_end = datetime.strptime(
                existing.planned_end, "%H:%M"
            )

            if start_dt < existing_end and end_dt > existing_start:
                conflicts.append(existing)

        if conflicts:
            names = ", ".join(
                f"{activity.name} ({activity.planned_start}–{activity.planned_end})"
                for activity in conflicts
            )
            self.last_add_activity_error = (
                f"Overlaps with: {names}."
            )
            return False

        self._remember()

        activity = Activity(
            id=uuid4().hex,
            name=name,
            planned_start=planned_start,
            planned_end=planned_end,
            planned_minutes=int(
                (end_dt - start_dt).total_seconds() // 60
            ),
            recurrence_weekdays=weekdays,
        )

        self.activities.append(activity)
        self.save()
        return True

    def delete_activity(self, activity_id):
        """
        Permanently remove an activity from the schedule.

        For a recurring added activity this also removes the recurrence,
        because the source instance is gone and rollover can no longer
        create future instances for it.
        """
        self._rollover_if_needed()

        activity = self.activity(activity_id)

        if activity is None:
            return False

        self._remember()

        if activity.running:
            self._finish_session(activity)

        self.activities = [
            item
            for item in self.activities
            if item.id != activity_id
        ]

        self.save()
        return True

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
        """Erase today's execution history while preserving the schedule."""
        self._rollover_if_needed()
        activity = self.activity(activity_id)

        if activity is None:
            return False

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
        return True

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

        restored = [
            _activity_from_dict(item)
            for item in snapshot.get("activities", [])
        ]

        self.activities = [
            activity
            for activity in restored
            if activity is not None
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

    def _finish_session(self, activity, now=None):
        """Commit a running session into scheduled/overtime/recovery buckets."""
        if not activity.active_started_at:
            return

        started = datetime.fromisoformat(activity.active_started_at)
        now = now or datetime.now()

        if activity.session_kind == SESSION_SCHEDULED:
            planned_end_dt = self._time_for_date(activity.planned_end, started.date())
            activity.scheduled_seconds += max(
                0,
                int((min(now, planned_end_dt) - started).total_seconds()),
            )
            activity.overtime_seconds += max(
                0,
                int((now - max(started, planned_end_dt)).total_seconds()),
            )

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
        activity.actual_finish = now.isoformat(timespec="seconds")
        activity.active_started_at = None
        activity.session_kind = None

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
    def _time_for_date(clock, day=None):
        day = day or datetime.now().date()
        parsed = datetime.strptime(clock, "%H:%M")
        return parsed.replace(year=day.year, month=day.month, day=day.day)


    @staticmethod
    def _today_time(clock):
        return DayController._time_for_date(clock)