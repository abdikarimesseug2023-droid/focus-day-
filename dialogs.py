"""
Mission Control Dialogs

Dialogs are used only for important decisions.

Everything else should be handled directly on the dashboard.
"""

from datetime import datetime

import customtkinter as ctk

from theme import (
    ACCENT,
    BACKGROUND,
    BORDER,
    CARD,
    GREEN,
    ORANGE,
    RED,
    SUBTEXT,
    TEXT,
    YELLOW,
)


class ChoiceDialog(ctk.CTkToplevel):

    def __init__(self, parent, title, message, choices, callback):

        super().__init__(parent)

        self.callback = callback

        self.title(title)

        self.geometry("430x420")
        self.minsize(360, 320)
        self.resizable(True, True)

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
                anchor="center",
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
# Note Editor
# ----------------------------------------------------

class NoteDialog(ctk.CTkToplevel):

    def __init__(self, parent, activity, controller):

        super().__init__(parent)

        self.controller = controller

        self.activity = activity

        self.title(f"Note — {activity.name}")

        self.geometry("440x320")
        self.minsize(360, 280)
        self.resizable(True, True)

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
            text=f"Notes — {activity.name}",
            font=("Helvetica", 18, "bold"),
            text_color=TEXT,
            wraplength=380,
            justify="left",
        ).pack(
            anchor="w",
            padx=22,
            pady=(22, 10),
        )

        self.textbox = ctk.CTkTextbox(
            frame,
            fg_color=BACKGROUND,
            text_color=TEXT,
            corner_radius=8,
            border_width=1,
            border_color=BORDER,
        )

        self.textbox.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=(0, 14),
        )

        self.textbox.insert(
            "1.0",
            activity.notes or "",
        )

        ctk.CTkButton(
            frame,
            text="Save Note",
            fg_color=ACCENT,
            hover_color=ACCENT,
            height=38,
            corner_radius=8,
            command=self.save,
        ).pack(
            fill="x",
            padx=22,
            pady=(0, 22),
        )

    def save(self):

        text = self.textbox.get(
            "1.0",
            "end",
        ).strip()

        self.controller.set_notes(
            self.activity.id,
            text,
        )

        self.destroy()


def ask_note(parent, activity, controller):

    NoteDialog(parent, activity, controller)


# ----------------------------------------------------
# Restart Confirmation
# ----------------------------------------------------

def confirm_restart(parent, activity, controller):

    message = (
        f"This clears all of today's scheduled, overtime, and "
        f"recovery time logged for '{activity.name}' and returns "
        "it to a fresh, unstarted state. This cannot be undone "
        "from here."
    )

    def handle(confirmed):

        if confirmed:
            controller.restart(activity.id)

    ChoiceDialog(

        parent,

        "Restart Activity?",

        message,

        [

            ("Yes, Restart", True, RED),

            ("Cancel", False, ACCENT),

        ],

        handle,

    )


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
    the current state of the activity and, for
    activities that haven't started, on whether
    the clock is before, inside, or after their
    scheduled window.
    """

    now = datetime.now().strftime("%H:%M")

    choices = []

    message = f"{activity.planned_start} — {activity.planned_end}"

    if activity.status == "cancelled":

        choices.append(
            ("Restore Activity", "restore", GREEN)
        )

        choices.append(
            ("Restart Activity", "restart", ORANGE)
        )

    elif activity.status == "running":

        choices.extend([

            ("End Session", "end", RED),

            ("Pause Session", "pause", ACCENT),

            ("Add Note", "note", SUBTEXT),

            ("Restart Activity", "restart", ORANGE),

            ("Cancel Activity", "cancel", RED),

        ])

    else:

        if now < activity.planned_start:

            message += (
                "\n\nScheduled session has not started. "
                f"Starts at {activity.planned_start}."
            )

        elif now < activity.planned_end:

            choices.append(
                ("Start Session", "start", GREEN)
            )

        else:

            choices.append(
                ("Recovery Session", "start", YELLOW)
            )

        choices.append(
            ("Add Note", "note", SUBTEXT)
        )

        choices.append(
            ("Restart Activity", "restart", ORANGE)
        )

        choices.append(
            ("Cancel Activity", "cancel", RED)
        )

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

        elif action == "note":
            ask_note(parent, activity, controller)

        elif action == "restart":
            confirm_restart(parent, activity, controller)

    ChoiceDialog(

        parent,

        activity.name,

        message,

        choices,

        perform,

    )