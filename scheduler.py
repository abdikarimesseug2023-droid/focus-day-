"""
Scheduler utilities.

The daily schedule is immutable.

This module never changes planned start or end times.

It only provides helper calculations for sessions.
"""

from datetime import datetime


def today(clock: str) -> datetime:
    """
    Convert HH:MM into today's datetime.
    """

    now = datetime.now()

    parsed = datetime.strptime(clock, "%H:%M")

    return parsed.replace(
        year=now.year,
        month=now.month,
        day=now.day,
    )


def seconds_until(clock: str):

    return max(
        0,
        int(
            (today(clock) - datetime.now()).total_seconds()
        ),
    )


def seconds_since(clock: str):

    return max(
        0,
        int(
            (datetime.now() - today(clock)).total_seconds()
        ),
    )


def activity_progress(start: str, end: str):
    """
    Returns

    progress %

    remaining seconds

    elapsed seconds

    for the scheduled block only.
    """

    start_time = today(start)

    end_time = today(end)

    total = max(
        1,
        int((end_time - start_time).total_seconds()),
    )

    elapsed = max(
        0,
        min(
            total,
            int(
                (datetime.now() - start_time).total_seconds()
            ),
        ),
    )

    remaining = max(0, total - elapsed)

    progress = int(elapsed / total * 100)

    return progress, remaining, elapsed


def activity_finished(end: str):

    return datetime.now() >= today(end)


def activity_started(start: str):

    return datetime.now() >= today(start)