"""
Mission Control Dialogs

Dialogs are used only for important decisions.

Everything else should be handled directly on the dashboard.
"""

from datetime import datetime

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk

from theme import (
    ACCENT,
    ACCENT_DARK,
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

# CARD_INSET / CARD_HOVER are used by a couple of dialogs (Add Activity's
# checkbox styling, Delete Activity's secondary button) but were never
# exported from theme.py. Referencing them unguarded caused a NameError
# mid-dialog-construction, which is what made the Add Activity popup show
# up with missing/blank controls. Pull them in if theme.py defines them,
# otherwise fall back to sane derived colors so nothing ever crashes.
try:
    from theme import CARD_INSET
except ImportError:
    CARD_INSET = CARD

try:
    from theme import CARD_HOVER
except ImportError:
    CARD_HOVER = BORDER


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

    now = datetime.now()
    start_dt = controller._time_for_date(activity.planned_start, now.date())
    end_dt = controller._time_for_date(activity.planned_end, now.date())

    choices = []

    message = f"{activity.planned_start} — {activity.planned_end}"

    if activity.status == "cancelled":

        choices.append(
            ("Restore Activity", "restore", GREEN)
        )

        choices.append(
            ("Restart Activity", "restart", ORANGE)
        )

        choices.append(
            ("Delete Activity", "delete", RED)
        )

    elif activity.status == "running":

        choices.extend([

            ("Delete Activity", "delete", RED),

            ("End Session", "end", RED),

            ("Pause Session", "pause", ACCENT),

            ("Restart Activity", "restart", ORANGE),

            ("Cancel Activity", "cancel", RED),

        ])

    else:

        choices.append(("Delete Activity", "delete", RED))

        if activity.status in {"completed", "recovered"}:
            message += "\n\nThis activity has already been finished. Restart it to log it again."

        elif now < start_dt:

            message += (
                "\n\nScheduled session has not started. "
                f"Starts at {activity.planned_start}."
            )

        elif now < end_dt:

            choices.append(("Start Session", "start", GREEN))

        else:

            choices.append(("Recovery Session", "start", YELLOW))

        choices.append(("Restart Activity", "restart", ORANGE))
        choices.append(("Cancel Activity", "cancel", RED))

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

        elif action == "restart":
            confirm_restart(parent, activity, controller)

        elif action == "delete":
            confirm_delete(parent, activity, controller)

    ChoiceDialog(

        parent,

        activity.name,

        message,

        choices,

        perform,

    )

# ----------------------------------------------------
def confirm_delete(parent, activity, controller):
    """Confirm permanent deletion of an activity/recurrence."""

    def perform_delete():
        if controller.delete_activity(activity.id):
            dialog.destroy()

    dialog = ctk.CTkToplevel(parent)
    dialog.title("Delete Activity")
    dialog.geometry("420x220")
    dialog.resizable(False, False)
    dialog.configure(fg_color=BACKGROUND)
    dialog.transient(parent)
    dialog.grab_set()

    frame = ctk.CTkFrame(
        dialog,
        fg_color=CARD,
        corner_radius=14,
        border_width=1,
        border_color=BORDER,
    )
    frame.pack(fill="both", expand=True, padx=16, pady=16)

    ctk.CTkLabel(
        frame,
        text="Delete Activity?",
        font=("Helvetica", 18, "bold"),
        text_color=TEXT,
    ).pack(anchor="w", padx=18, pady=(16, 4))

    ctk.CTkLabel(
        frame,
        text=(
            f'"{activity.name}" will be removed permanently. '
            "A recurring activity will not appear again."
        ),
        font=("Helvetica", 10),
        text_color=SUBTEXT,
        wraplength=360,
        justify="left",
    ).pack(fill="x", padx=18, pady=(0, 14))

    buttons = ctk.CTkFrame(frame, fg_color="transparent")
    buttons.pack(fill="x", padx=18, pady=(0, 14))

    ctk.CTkButton(
        buttons,
        text="Keep Activity",
        height=34,
        fg_color=CARD_INSET,
        hover_color=CARD_HOVER,
        text_color=TEXT,
        command=dialog.destroy,
    ).pack(side="left", fill="x", expand=True, padx=(0, 5))

    ctk.CTkButton(
        buttons,
        text="Delete Permanently",
        height=34,
        fg_color=RED,
        hover_color=RED,
        text_color="white",
        command=perform_delete,
    ).pack(side="right", fill="x", expand=True, padx=(5, 0))


# ----------------------------------------------------
# Add Activity
# ----------------------------------------------------
#
# This dialog is deliberately built with plain tkinter/ttk widgets on a
# plain tk.Toplevel (NOT ctk.CTkToplevel) and laid out with fixed .place()
# coordinates.
#
# Why not CustomTkinter here:
#   CTkToplevel applies CustomTkinter's own DPI/scaling transform to the
#   window. Native tkinter/ttk children placed inside it with raw pixel
#   .place() coordinates are NOT scaled the same way, so on macOS
#   (especially Retina displays) the two scaling systems disagree and
#   widgets can render blank, get clipped, or land outside the visible
#   frame. A plain tk.Toplevel has no such transform, so a fixed .place()
#   layout is fully deterministic.
#
# Every widget below is placed at an explicit x/y/width/height inside a
# frame that is itself placed at a fixed inset inside the 500x700 window,
# so nothing can be pushed outside the visible popup.

# Weekday checkboxes, Monday-first, using Python's datetime.weekday()
# convention: Monday=0 .. Sunday=6. This is the single source of truth
# for label -> weekday-number mapping used by the Add Activity dialog.
WEEKDAYS = [
    ("Mon", 0),
    ("Tue", 1),
    ("Wed", 2),
    ("Thu", 3),
    ("Fri", 4),
    ("Sat", 5),
    ("Sun", 6),
]


class AddActivityDialog(tk.Toplevel):

    def __init__(self, parent, controller, on_added=None):
        super().__init__(parent)
        self.controller = controller
        self.on_added = on_added

        self.title("Add Activity")
        self.geometry("500x700")
        self.resizable(False, False)
        self.configure(bg=BACKGROUND)
        self.transient(parent)
        self.grab_set()

        self.surface = tk.Frame(
            self, bg=CARD, highlightbackground=BORDER,
            highlightthickness=1, bd=0
        )
        self.surface.place(x=18, y=18, width=464, height=664)

        self._label("Add Activity", 24, 24, 416, 34, ("Helvetica", 22, "bold"), TEXT)
        self._label("Add a new activity to today's timeline.", 24, 64, 416, 24, ("Helvetica", 11), SUBTEXT)

        self._label("Activity name", 24, 112, 416, 22, ("Helvetica", 11, "bold"), TEXT)
        self.name = self._entry("e.g. Read paper", 24, 140)

        self._label("Start time  (HH:MM)", 24, 190, 416, 22, ("Helvetica", 11, "bold"), TEXT)
        self.start = self._entry("14:30", 24, 218)

        self._label("End time  (HH:MM)", 24, 268, 416, 22, ("Helvetica", 11, "bold"), TEXT)
        self.end = self._entry("15:30", 24, 296)

        self._label("Repeat on", 24, 346, 416, 22, ("Helvetica", 11, "bold"), TEXT)

        # One checkbox per weekday, laid out in a single row, plus a
        # separate "Every day" checkbox that selects/clears all seven.
        self.weekday_vars = {
            day_number: tk.BooleanVar(value=False)
            for _, day_number in WEEKDAYS
        }

        checkbox_row = tk.Frame(self.surface, bg=CARD)
        checkbox_row.place(x=24, y=374, width=416, height=30)

        day_width = 416 // len(WEEKDAYS)

        self.weekday_checks = {}

        for index, (label, day_number) in enumerate(WEEKDAYS):
            check = tk.Checkbutton(
                checkbox_row, text=label,
                variable=self.weekday_vars[day_number],
                bg=CARD, fg=TEXT, selectcolor=CARD_INSET,
                activebackground=CARD, activeforeground=TEXT,
                font=("Helvetica", 10), bd=0,
                highlightthickness=0, cursor="hand2",
                command=self._sync_every_day_checkbox,
            )
            check.place(x=index * day_width, y=0, width=day_width, height=30)
            self.weekday_checks[day_number] = check

        self.every_day_var = tk.BooleanVar(value=False)
        self.every_day_check = tk.Checkbutton(
            self.surface, text="Every day",
            variable=self.every_day_var,
            bg=CARD, fg=TEXT, selectcolor=CARD_INSET,
            activebackground=CARD, activeforeground=TEXT,
            font=("Helvetica", 10, "bold"), bd=0,
            highlightthickness=0, cursor="hand2",
            command=self._toggle_every_day,
        )
        self.every_day_check.place(x=24, y=410, width=200, height=26)

        self.error = tk.Label(
            self.surface, text="", bg=CARD, fg=RED,
            font=("Helvetica", 10, "bold"), anchor="w",
            justify="left", wraplength=416
        )
        self.error.place(x=24, y=448, width=416, height=60)

        self.enter_button = tk.Button(
            self.surface, text="ENTER  •  ADD TO TIMELINE",
            bg=ACCENT, activebackground=ACCENT_DARK,
            fg="white", activeforeground="white",
            relief="flat", bd=0, font=("Helvetica", 12, "bold"),
            cursor="hand2", command=self.submit
        )
        self.enter_button.place(x=24, y=520, width=416, height=44)

        for widget in (self.name, self.start, self.end):
            widget.bind("<Return>", self._return_submit)
        self.bind("<Return>", self._return_submit)

        self.update_idletasks()
        self.lift()
        self.focus_force()
        self.name.focus_set()

    def _label(self, text, x, y, width, height, font, fg):
        label = tk.Label(self.surface, text=text, bg=CARD, fg=fg, font=font, anchor="w")
        label.place(x=x, y=y, width=width, height=height)
        return label

    def _entry(self, placeholder, x, y):
        entry = tk.Entry(
            self.surface, bg=CARD_INSET, fg=SUBTEXT, insertbackground=TEXT,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT,
            font=("Helvetica", 12)
        )
        entry.place(x=x, y=y, width=416, height=38)
        entry.insert(0, placeholder)

        def focus_in(event):
            if entry.get() == placeholder:
                entry.delete(0, "end")
                entry.configure(fg=TEXT)

        def focus_out(event):
            if not entry.get().strip():
                entry.insert(0, placeholder)
                entry.configure(fg=SUBTEXT)

        entry.bind("<FocusIn>", focus_in)
        entry.bind("<FocusOut>", focus_out)
        return entry

    def _value(self, entry, placeholder):
        value = entry.get().strip()
        return "" if value == placeholder else value

    def _selected_weekdays(self):
        return sorted(
            day_number
            for day_number, var in self.weekday_vars.items()
            if var.get()
        )

    def _sync_every_day_checkbox(self):
        """Keep the 'Every day' checkbox reflecting whether all 7 are checked."""
        self.every_day_var.set(len(self._selected_weekdays()) == len(WEEKDAYS))

    def _toggle_every_day(self):
        """Checking/unchecking 'Every day' selects/clears all 7 weekday boxes."""
        checked = self.every_day_var.get()
        for var in self.weekday_vars.values():
            var.set(checked)

    def _return_submit(self, event=None):
        self.submit()
        return "break"

    def submit(self):
        name = self._value(self.name, "e.g. Read paper")
        start = self._value(self.start, "14:30")
        end = self._value(self.end, "15:30")
        weekdays = self._selected_weekdays()

        if not name:
            self.error.configure(text="Enter an activity name.")
            self.name.focus_set()
            return False

        try:
            datetime.strptime(start, "%H:%M")
            datetime.strptime(end, "%H:%M")
        except ValueError:
            self.error.configure(text="Use 24-hour time, e.g. 14:30.")
            return False

        if not weekdays:
            self.error.configure(text="Select at least one day of the week.")
            return False

        # Overlap validation, conflicting-activity detection, and every
        # other rule live in controller.add_activity — this dialog does
        # not duplicate that logic. On failure the popup stays open and
        # shows exactly what the controller reports.
        added = self.controller.add_activity(name, start, end, weekdays)
        if not added:
            self.error.configure(
                text=(self.controller.last_add_activity_error or "Could not add this activity.")
            )
            return False

        if self.on_added is not None:
            self.on_added()
        self.grab_release()
        self.destroy()
        return True


def ask_add_activity(parent, controller, on_added=None):
    return AddActivityDialog(parent, controller, on_added)