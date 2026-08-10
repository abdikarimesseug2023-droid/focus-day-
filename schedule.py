"""
Immutable daily plan for Focus Day.

This file defines the planned schedule only.

The schedule NEVER changes during the day.

State.py is responsible for tracking what actually happened.
"""

from datetime import datetime

# --------------------------------------------------
# Fixed Daily Schedule
# --------------------------------------------------

schedule = [
    ("11:00", "11:20", "Morning Planning"),
    ("11:20", "13:20", "Applications"),
    ("13:20", "14:00", "Lunch"),
    ("14:00", "16:00", "Literature Reading"),
    ("16:20", "18:20", "Class"),
    ("19:00", "21:00", "Football"),
    ("21:00", "23:00", "Girlfriend"),
]


# Validate the immutable plan once at import time. Invalid or overlapping
# blocks are developer errors and should fail clearly rather than creating
# ambiguous current/next states at runtime.
def _validate_schedule():
    parsed = []
    for start, end, name in schedule:
        start_dt = datetime.strptime(start, "%H:%M")
        end_dt = datetime.strptime(end, "%H:%M")
        if end_dt <= start_dt:
            raise ValueError(f"Invalid schedule block: {name} ({start}-{end})")
        parsed.append((start_dt, end_dt, name))
    parsed.sort(key=lambda item: item[0])
    for previous, current in zip(parsed, parsed[1:]):
        if current[0] < previous[1]:
            raise ValueError(
                f"Overlapping schedule blocks: {previous[2]} and {current[2]}"
            )

_validate_schedule()


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def activity_duration_minutes(start: str, end: str) -> int:
    start_dt = datetime.strptime(start, "%H:%M")
    end_dt = datetime.strptime(end, "%H:%M")
    return int((end_dt - start_dt).total_seconds() // 60)


def current_planned_activity(now=None):
    """
    Returns the activity that SHOULD be happening now.

    Returns:
        (start, end, name)
        or None
    """

    if now is None:
        now = datetime.now()

    current = now.strftime("%H:%M")

    for activity in schedule:
        start, end, _ = activity

        if start <= current < end:
            return activity

    return None


def next_planned_activity(now=None):
    """
    Returns the next planned activity.
    """

    if now is None:
        now = datetime.now()

    current = now.strftime("%H:%M")

    for activity in schedule:
        if activity[0] > current:
            return activity

    return None


def previous_activity(now=None):
    """
    Returns the most recent scheduled activity.
    """

    if now is None:
        now = datetime.now()

    current = now.strftime("%H:%M")

    previous = None

    for activity in schedule:

        if activity[0] <= current:
            previous = activity
        else:
            break

    return previous


def activity_by_name(name: str):

    for activity in schedule:

        if activity[2] == name:
            return activity

    return None


def get_status():
    """
    Compatibility helper for older UI code.

    Returns:
        activity,
        remaining_minutes,
        remaining_clock,
        progress,
        next_activity

    Current means the activity whose scheduled window contains now.
    If there is no current activity, next_activity is always the
    earliest future scheduled activity. Once the final scheduled
    window has ended, next_activity is None rather than a stale past
    activity or a negative countdown.
    """

    now = datetime.now()

    current = current_planned_activity(now)
    next_item = next_planned_activity(now)

    if current is None:
        return (
            "Free Time",
            0,
            "--:--:--",
            0,
            next_item,
        )

    start, end, activity = current

    start_dt = datetime.strptime(start, "%H:%M").replace(
        year=now.year,
        month=now.month,
        day=now.day,
    )

    end_dt = datetime.strptime(end, "%H:%M").replace(
        year=now.year,
        month=now.month,
        day=now.day,
    )

    total = max(
        1,
        int((end_dt - start_dt).total_seconds()),
    )

    remaining = max(
        0,
        int((end_dt - now).total_seconds()),
    )

    elapsed = min(
        total,
        total - remaining,
    )

    progress = int(elapsed / total * 100)

    remaining_clock = (
        f"{remaining // 3600:02}:"
        f"{(remaining % 3600)//60:02}:"
        f"{remaining % 60:02}"
    )

    return (
        activity,
        remaining // 60,
        remaining_clock,
        progress,
        next_item,
    )