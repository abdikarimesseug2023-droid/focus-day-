"""
Statistics engine.

This module performs read-only calculations.

It never modifies application state.
"""


def planned_seconds(activities):
    """
    Total scheduled work for today.
    Cancelled activities do not count.
    """

    return sum(
        activity.planned_seconds
        for activity in activities
        if activity.status != "cancelled"
    )


def completed_seconds(activities, elapsed):
    """
    Total work completed today.

    Includes

    - scheduled sessions
    - overtime sessions
    - recovery sessions
    """

    return sum(
        elapsed(activity)
        for activity in activities
        if activity.status in {
            "running",
            "completed",
            "recovered",
            "missed",
            "planned",
            "skipped",
        }
    )


def scheduled_seconds(activities):

    return sum(
        activity.scheduled_seconds
        for activity in activities
    )


def overtime_seconds(activities):

    return sum(
        activity.overtime_seconds
        for activity in activities
    )


def recovery_seconds(activities):

    return sum(
        activity.recovery_seconds
        for activity in activities
    )


def missed_seconds(activities):

    return sum(
        max(
            0,
            activity.planned_seconds - activity.actual_seconds
        )
        for activity in activities
        if activity.status != "cancelled"
    )


def completion_percent(activities, elapsed):

    planned = planned_seconds(activities)

    if planned == 0:
        return 0

    return min(
        100,
        int(
            completed_seconds(
                activities,
                elapsed,
            )
            / planned
            * 100
        ),
    )


def focus_breakdown(activities):
    """
    Returns a dictionary that can later power

    charts
    weekly reports
    dashboard cards
    """

    planned = planned_seconds(activities)

    scheduled = scheduled_seconds(activities)

    overtime = overtime_seconds(activities)

    recovery = recovery_seconds(activities)

    completed = scheduled + overtime + recovery

    return {
        "planned": planned,
        "scheduled": scheduled,
        "overtime": overtime,
        "recovery": recovery,
        "completed": completed,
        "missed": max(0, planned - completed),
        "completion": (
            int(completed / planned * 100)
            if planned
            else 0
        ),
    }

def activity_completion(activity, elapsed_seconds):
    """
    Percentage of the activity's planned duration represented by
    actual worked time. Overtime/recovery count as work, but the
    displayed percentage is capped at 100%.
    """

    planned = activity.planned_seconds

    if planned <= 0:
        return 0

    worked = max(
        0,
        elapsed_seconds(activity),
    )

    return min(
        100,
        int(worked / planned * 100),
    )