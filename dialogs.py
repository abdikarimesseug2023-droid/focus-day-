"""
Mission Control Dialogs

Dialogs are used only for important decisions.

Everything else should be handled directly on the dashboard.
"""

import customtkinter as ctk

from theme import (
    ACCENT,
    BACKGROUND,
    BORDER,
    CARD,
    GREEN,
    RED,
    SUBTEXT,
    TEXT,
)


class ChoiceDialog(ctk.CTkToplevel):

    def __init__(self, parent, title, message, choices, callback):

        super().__init__(parent)

        self.callback = callback

        self.title(title)

        self.geometry("430x310")

        self.resizable(False, False)

        self.configure(fg_color=BACKGROUND)

        self.transient(parent)

        self.grab_set()

        frame = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )

        frame.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=18,
        )

        ctk.CTkLabel(
            frame,
            text=title,
            font=("Helvetica", 20, "bold"),
            text_color=TEXT,
            wraplength=360,
            justify="left",
        ).pack(
            anchor="w",
            padx=24,
            pady=(24, 10),
        )

        ctk.CTkLabel(
            frame,
            text=message,
            font=("Helvetica", 13),
            text_color=SUBTEXT,
            wraplength=360,
            justify="left",
        ).pack(
            anchor="w",
            padx=24,
            pady=(0, 18),
        )

        for label, value, color in choices:

            ctk.CTkButton(
                frame,
                text=label,
                fg_color=color,
                hover_color=color,
                height=38,
                corner_radius=8,
                command=lambda v=value: self.choose(v),
            ).pack(
                fill="x",
                padx=24,
                pady=4,
            )

    def choose(self, value):

        self.callback(value)

        self.destroy()


# ----------------------------------------------------
# Football Decision
# ----------------------------------------------------

def ask_football(parent, completion, recommendation, callback):

    message = (
        f"You completed {completion}% of today's plan.\n\n"
        f"Recommended option: {recommendation}\n\n"
        "You are always free to choose differently."
    )

    ChoiceDialog(

        parent,

        "Evening Decision",

        message,

        [

            ("Play Football", True, GREEN),

            ("Skip Football", False, RED),

        ],

        callback,

    )


# ----------------------------------------------------
# Activity Menu
# ----------------------------------------------------

def activity_controls(parent, activity, controller):
    """
    Opens only when an activity is clicked.

    The available actions depend entirely on
    the current state of the activity.
    """

    choices = []

    if activity.status == "cancelled":

        choices.append(
            ("Restore Activity", "restore", GREEN)
        )

    elif activity.status == "running":

        choices.extend([

            ("End Session", "end", RED),

            ("Pause Session", "pause", ACCENT),

            ("Cancel Activity", "cancel", RED),

        ])

    else:

        choices.extend([

            ("Start Session", "start", GREEN),

            ("Cancel Activity", "cancel", RED),

        ])

    def perform(action):

        if action == "start":
            controller.start(activity.id)

        elif action == "pause":
            controller.pause(activity.id)

        elif action == "end":
            controller.end(activity.id)

        elif action == "cancel":
            controller.cancel(activity.id)

        elif action == "restore":
            controller.restore(activity.id)

    ChoiceDialog(

        parent,

        activity.name,

        f"{activity.planned_start} — {activity.planned_end}",

        choices,

        perform,

    )