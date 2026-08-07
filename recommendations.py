"""
Mission Advisor

Produces intelligent recommendations based on the current state of the day.

This module NEVER changes state.

It only observes and advises.
"""

from datetime import datetime


def recommendation(controller):

    current = controller.current()

    running = controller.running()

    completion = controller.daily_completion()

    next_activity = controller.next_activity()

    # --------------------------------------------------
    # Running Activity
    # --------------------------------------------------

    if running:

        overtime = controller.overtime_seconds(running)

        if overtime > 0:

            mins = overtime // 60

            return (
                "OVERTIME",
                f"You are {mins} minutes beyond the planned finish.",
                "Finish at a natural stopping point instead of quitting mid-thought."
            )

        return (
            "FOCUS MODE",
            f"Currently working on {running.name}.",
            "Stay on a single task. Protect this block from distractions."
        )

    # --------------------------------------------------
    # Waiting To Start
    # --------------------------------------------------

    if current:

        remaining = controller.remaining_seconds(current) // 60

        if current.status == "planned":

            return (
                "READY TO START",
                f"{current.name} is scheduled right now.",
                "Press Start when you begin. Delay is recorded automatically."
            )

        if current.status == "missed":

            return (
                "MISSED BLOCK",
                f"{current.name} was skipped.",
                "You can recover it later without changing today's schedule."
            )

    # --------------------------------------------------
    # Football Decision
    # --------------------------------------------------

    if controller.should_prompt_football():

        choice = controller.football_recommendation()

        if choice == "Football":

            return (
                "EVENING DECISION",
                f"Daily completion: {completion}%",
                "You've earned football today."
            )

        return (
            "EVENING DECISION",
            f"Daily completion: {completion}%",
            "Deep Work is recommended before football."
        )

    # --------------------------------------------------
    # Upcoming Activity
    # --------------------------------------------------

    if next_activity:

        minutes = max(
            0,
            int(
                (
                    controller._today_time(
                        next_activity.planned_start
                    )
                    - datetime.now()
                ).total_seconds()
                // 60
            )
        )

        return (

            "COMING UP",

            f"{next_activity.name} begins in {minutes} minutes.",

            "Finish your current thoughts and prepare to transition."
        )

    # --------------------------------------------------
    # Day Finished
    # --------------------------------------------------

    return (

        "DAY COMPLETE",

        "Today's planned schedule has ended.",

        "Review your progress and recharge for tomorrow."
    )