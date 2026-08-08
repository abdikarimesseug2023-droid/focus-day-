"""
Mission Control Cards

Presentation layer only.

Cards never mutate application state directly.
"""

from datetime import datetime, timedelta

import customtkinter as ctk

from dialogs import activity_controls
from daily_notes import get_notes, save_notes
from recommendations import recommendation
from schedule import schedule
from theme import *
from widgets import (
    CountdownLabel,
    MetricTile,
    MissionButton,
    MissionProgress,
    ProgressRing,
    ScrollCard,
    SectionHeader,
    SegmentedProgressBar,
    StatusPill,
)


# ==========================================================
# CLOCK CARD
# ==========================================================


class ClockCard:

    def __init__(self, parent):

        SectionHeader(
            parent,
            "SYSTEM TIME",
            "Local"
        )

        self.clock = ctk.CTkLabel(
            parent,
            text="00:00:00",
            font=BIG_TIME,
            text_color=TEXT,
        )

        self.clock.pack(
            pady=(10, 5)
        )

        self.date = ctk.CTkLabel(
            parent,
            text="",
            font=BODY,
            text_color=SUBTEXT,
        )

        self.date.pack(
            pady=(0, 20)
        )

        self.update()

    def update(self):

        now = datetime.now()

        self.clock.configure(
            text=now.strftime("%H:%M:%S")
        )

        self.date.configure(
            text=now.strftime("%A • %d %B %Y")
        )

        self.clock.after(
            CLOCK_REFRESH,
            self.update,
        )


# ==========================================================
# CURRENT MISSION
# ==========================================================


class MissionCard:
    """
    Shows whichever activity focus_activity() selects, and puts
    the action button into one of four states:

      not yet open     -> disabled, "Starts at HH:MM"
      inside window     -> "Start Session"
      running           -> "End Session"
      window has closed -> "Recovery Session"
    """

    def __init__(self, parent, controller):

        self.controller = controller

        SectionHeader(
            parent,
            "CURRENT MISSION",
            "Live"
        )

        self.name = ctk.CTkLabel(
            parent,
            text="No Activity",
            font=MISSION_FONT,
            text_color=TEXT,
            wraplength=320,
            justify="center"
        )

        self.name.pack(
            pady=(5, 8)
        )

        self.status = StatusPill(
            parent,
            "planned"
        )

        self.status.pack(
            pady=(0, 18)
        )

        self.countdown = CountdownLabel(
            parent
        )

        self.countdown.pack(
            pady=(0, 6)
        )

        self.overtime_label = ctk.CTkLabel(
            parent,
            text="",
            font=SMALL,
            text_color=BLUE,
        )

        self.overtime_label.pack(
            pady=(0, 12)
        )

        self.progress = MissionProgress(
            parent
        )

        self.progress.pack(
            fill="x",
            padx=28
        )

        self.percent = ctk.CTkLabel(
            parent,
            text="0%",
            font=BODY,
            text_color=SUBTEXT
        )

        self.percent.pack(
            pady=(10, 15)
        )

        self.action_row = ctk.CTkFrame(
            parent,
            fg_color="transparent",
        )

        self.action_row.pack(
            padx=30,
            fill="x",
            pady=(0, 18),
        )

        self.action = MissionButton(
            self.action_row,
            "Start Session",
            self.action_pressed
        )

        self.action.pack(
            side="left",
            expand=True,
            fill="x",
        )

        self.pause_button = MissionButton(
            self.action_row,
            "Pause",
            self.pause_pressed,
        )

        # Only shown while a session is actually running.
        self.pause_visible = False

        self.activity = None

        self.refresh()

    def action_pressed(self):

        if self.activity is None:
            return

        if self.activity.status == "running":

            self.controller.end(
                self.activity.id
            )

        else:

            self.controller.start(
                self.activity.id
            )

        self.refresh()

    def pause_pressed(self):

        if self.activity is None:
            return

        self.controller.pause(
            self.activity.id
        )

        self.refresh()

    def _set_pause_visible(self, visible):

        if visible and not self.pause_visible:

            self.action.pack_configure(
                padx=(0, 6)
            )

            self.pause_button.pack(
                side="left",
                expand=True,
                fill="x",
                padx=(6, 0),
            )

            self.pause_visible = True

        elif not visible and self.pause_visible:

            self.pause_button.pack_forget()

            self.action.pack_configure(
                padx=0
            )

            self.pause_visible = False

    def refresh(self):

        self.controller.refresh()

        self.activity = self.controller.focus_activity()

        if self.activity is None:

            self.name.configure(
                text="Free Time"
            )

            self.status.configure(
                text="FREE"
            )

            self.countdown.set(0)

            self.countdown.configure(
                text_color=TEXT
            )

            self.overtime_label.configure(
                text=""
            )

            self.progress.set(0)

            self.percent.configure(
                text=""
            )

            self._set_pause_visible(False)

            self.action.configure(
                text="Start Session",
                state="disabled",
            )

        else:

            now_clock = datetime.now().strftime("%H:%M")

            self.name.configure(
                text=self.activity.name
            )

            self.status.configure(
                text=self.activity.status.upper()
            )

            if self.activity.status == "running":

                self.action.configure(
                    state="normal",
                    text="End Session",
                )

                self._set_pause_visible(True)

            elif now_clock < self.activity.planned_start:

                self.action.configure(
                    state="disabled",
                    text=f"Starts at {self.activity.planned_start}",
                )

                self._set_pause_visible(False)

            elif now_clock < self.activity.planned_end:

                self.action.configure(
                    state="normal",
                    text="Start Session",
                )

                self._set_pause_visible(False)

            else:

                self.action.configure(
                    state="normal",
                    text="Recovery Session",
                )

                self._set_pause_visible(False)

            remaining = self.controller.remaining_seconds(
                self.activity
            )

            self.countdown.set(
                remaining
            )

            overtime = self.controller.overtime_seconds(
                self.activity
            )

            if overtime > 0:

                self.countdown.configure(
                    text_color=BLUE
                )

                self.overtime_label.configure(
                    text=f"+{overtime // 60} min overtime"
                )

            else:

                self.countdown.configure(
                    text_color=TEXT
                )

                self.overtime_label.configure(
                    text=""
                )

            # Progress always represents time worked against the
            # planned duration - scheduled + overtime + recovery,
            # updated live while a session is running - never a
            # count of sessions. See DayController.live_completion_percent.
            progress = self.controller.live_completion_percent(
                self.activity
            )

            self.progress.set(
                progress / 100
            )

            recovering = self.controller.is_recovery_session(
                self.activity
            )

            self.percent.configure(
                text=f"{progress}% {'Recovered' if recovering else 'Complete'}"
            )

        self.name.after(
            UI_REFRESH,
            self.refresh
        )


# ==========================================================
# TIMELINE ROW
# ==========================================================


class TimelineRow(ctk.CTkFrame):

    def __init__(self, parent, activity, controller):

        super().__init__(
            parent,
            fg_color=CARD_INSET,
            corner_radius=10,
        )

        self.activity = activity
        self.controller = controller

        self.pack(
            fill="x",
            padx=8,
            pady=5,
        )

        self.columnconfigure(1, weight=1)

        self.time = ctk.CTkLabel(
            self,
            text=f"{activity.planned_start}",
            width=60,
            font=SMALL,
            text_color=SUBTEXT,
        )

        self.time.grid(
            row=0,
            column=0,
            padx=(12, 10),
            pady=(12, 4),
            sticky="w",
        )

        self.title = ctk.CTkLabel(
            self,
            text=activity.name,
            anchor="w",
            font=BODY_BOLD,
            text_color=TEXT,
        )

        self.title.grid(
            row=0,
            column=1,
            sticky="ew",
            pady=(12, 4),
        )

        self.note_marker = ctk.CTkLabel(
            self,
            text="📝" if activity.notes else "",
            font=SMALL,
            text_color=SUBTEXT,
            width=18,
        )

        self.note_marker.grid(
            row=0,
            column=2,
            padx=(0, 4),
            pady=(12, 4),
        )

        self.status = StatusPill(
            self,
            activity.status,
        )

        self.status.grid(
            row=0,
            column=3,
            padx=10,
            pady=(12, 4),
        )

        self.bar = SegmentedProgressBar(
            self,
            height=8,
        )

        self.bar.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=12,
            pady=(0, 12),
        )

        self.bind("<Button-1>", self.clicked)
        self.time.bind("<Button-1>", self.clicked)
        self.title.bind("<Button-1>", self.clicked)
        self.status.bind("<Button-1>", self.clicked)

        self.update_bar()

    def clicked(self, event=None):

        activity_controls(
            self,
            self.activity,
            self.controller,
        )

    def update_bar(self):

        scheduled, overtime, recovery = self.controller.time_breakdown(
            self.activity
        )

        self.bar.set(
            scheduled,
            overtime,
            recovery,
            self.activity.planned_seconds,
        )

    def refresh(self):

        activity = self.activity

        self.status.configure(
            text=activity.status.upper()
        )

        self.note_marker.configure(
            text="📝" if activity.notes else ""
        )

        if activity.status == "running":

            self.configure(
                fg_color=CARD_HOVER
            )

        elif activity.status == "completed":

            self.configure(
                fg_color=GREEN_DARK
            )

        elif activity.status == "recovered":

            self.configure(
                fg_color=YELLOW_DARK
            )

        elif activity.status == "missed":

            self.configure(
                fg_color="#332321"
            )

        else:

            self.configure(
                fg_color=CARD_INSET
            )

        self.update_bar()


# ==========================================================
# TIMELINE CARD
# ==========================================================


class TimelineCard:

    def __init__(self, parent, controller):

        self.controller = controller

        SectionHeader(
            parent,
            "TODAY'S TIMELINE",
            "Click any activity"
        )

        self.scroll = ScrollCard(parent)

        self.scroll.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 12),
        )

        self.rows = []

        self.build()

        self.refresh()

    def build(self):

        for widget in self.scroll.winfo_children():
            widget.destroy()

        self.rows.clear()

        for activity in self.controller.timeline_activities():

            row = TimelineRow(
                self.scroll,
                activity,
                self.controller,
            )

            self.rows.append(row)

    def refresh(self):

        self.controller.refresh()

        current = self.controller.current()

        for row in self.rows:

            row.refresh()

            if current and row.activity.id == current.id:

                row.configure(
                    border_width=2,
                    border_color=ACCENT,
                )

            else:

                row.configure(
                    border_width=0,
                )

        self.scroll.after(
            UI_REFRESH,
            self.refresh,
        )


# ==========================================================
# NEXT ACTIVITY CARD
# ==========================================================

class NextCard:

    def __init__(self, parent, controller):

        self.controller = controller

        SectionHeader(
            parent,
            "UP NEXT",
            "Prepare Early"
        )

        self.time = ctk.CTkLabel(
            parent,
            text="--:--",
            font=BIG_NUMBER,
            text_color=ACCENT,
        )

        self.time.pack(
            pady=(10, 0)
        )

        self.name = ctk.CTkLabel(
            parent,
            text="No upcoming activity",
            font=MISSION_FONT,
            text_color=TEXT,
            wraplength=300,
            justify="center",
        )

        self.name.pack(
            pady=(5, 15)
        )

        self.remaining = ctk.CTkLabel(
            parent,
            text="",
            font=BODY,
            text_color=SUBTEXT,
        )

        self.remaining.pack(
            pady=(0, 20)
        )

        self.refresh()

    def refresh(self):

        activity = self.controller.next_activity()

        if activity is None:

            self.time.configure(
                text="DONE"
            )

            self.name.configure(
                text="No more activities today."
            )

            self.remaining.configure(
                text=""
            )

        else:

            self.time.configure(
                text=activity.planned_start
            )

            self.name.configure(
                text=activity.name
            )

            seconds = max(
                0,
                int(
                    (
                        self.controller._today_time(
                            activity.planned_start
                        ) - datetime.now()
                    ).total_seconds()
                ),
            )

            minutes = seconds // 60

            self.remaining.configure(
                text=f"Starts in {minutes} min"
            )

        self.time.after(
            UI_REFRESH,
            self.refresh,
        )


# ==========================================================
# DAILY GOALS CARD
# ==========================================================

class DailyGoalsCard:

    def __init__(self, parent, controller):

        self.controller = controller
        self.current_day = datetime.now().date()

        SectionHeader(
            parent,
            "DAILY PROGRESS",
            None
        )

        self.day_label = ctk.CTkLabel(
            parent,
            text="Today",
            font=("Helvetica", 13, "bold"),
            text_color=SUBTEXT,
        )
        self.day_label.pack(pady=(0, 8))

        self.textbox = ctk.CTkTextbox(
            parent,
            fg_color=CARD_INSET,
            text_color=TEXT,
            border_width=1,
            border_color=DIVIDER,
            corner_radius=10,
            font=("Helvetica", 13),
            wrap="word",
        )
        self.textbox.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=(0, 8),
        )

        self.textbox.bind("<KeyRelease>", self._save)
        self.textbox.bind("<Return>", self._number_next_line)

        navigation = ctk.CTkFrame(
            parent,
            fg_color="transparent",
        )
        navigation.pack(
            fill="x",
            padx=18,
            pady=(0, 12),
        )

        self.previous_button = ctk.CTkButton(
            navigation,
            text="← Previous",
            width=105,
            height=32,
            corner_radius=8,
            fg_color=CARD_INSET,
            hover_color=CARD_HOVER,
            text_color=TEXT,
            command=self.previous_day,
        )
        self.previous_button.pack(side="left")

        self.today_button = ctk.CTkButton(
            navigation,
            text="Today",
            width=80,
            height=32,
            corner_radius=8,
            fg_color=ACCENT,
            hover_color=ACCENT_DARK,
            text_color="white",
            command=self.go_today,
        )
        self.today_button.pack(side="left", expand=True)

        self.next_button = ctk.CTkButton(
            navigation,
            text="Next →",
            width=105,
            height=32,
            corner_radius=8,
            fg_color=CARD_INSET,
            hover_color=CARD_HOVER,
            text_color=TEXT,
            command=self.next_day,
            state="disabled",
        )
        self.next_button.pack(side="right")

        self.load_day()

    def _save(self, event=None):
        save_notes(
            self.textbox.get("1.0", "end-1c"),
            self.current_day.isoformat(),
        )

    def _number_next_line(self, event=None):
        # Enter creates the next numbered note. Visual wrapping does not.
        text = self.textbox.get("1.0", "end-1c")
        lines = text.split("\n")
        highest = 0

        for line in lines:
            stripped = line.lstrip()
            if ". " in stripped:
                prefix = stripped.split(". ", 1)[0]
                if prefix.isdigit():
                    highest = max(highest, int(prefix))

        next_number = highest + 1
        self.textbox.insert("insert", f"\n{next_number}. ")
        self._save()
        return "break"

    def load_day(self):
        self.textbox.unbind("<KeyRelease>")
        self.textbox.unbind("<Return>")
        self.textbox.delete("1.0", "end")

        text = get_notes(self.current_day.isoformat())

        if text:
            self.textbox.insert("1.0", text)
        else:
            self.textbox.insert("1.0", "1. ")

        self.textbox.bind("<KeyRelease>", self._save)
        self.textbox.bind("<Return>", self._number_next_line)

        today = datetime.now().date()

        if self.current_day == today:
            self.day_label.configure(text="Today")
            self.next_button.configure(state="disabled")
        else:
            self.day_label.configure(
                text=self.current_day.strftime("%A • %d %B %Y")
            )
            self.next_button.configure(state="normal")

    def _move_day(self, amount):
        new_day = self.current_day + timedelta(days=amount)

        if new_day > datetime.now().date():
            return

        self._save()
        self.current_day = new_day
        self.load_day()

    def previous_day(self):
        self._move_day(-1)

    def next_day(self):
        self._move_day(1)

    def go_today(self):
        self._save()
        self.current_day = datetime.now().date()
        self.load_day()


# ==========================================================
# FOCUS TIMER CARD
# ==========================================================

class FocusTimerCard:

    def __init__(self, parent, timer):

        self.timer = timer

        SectionHeader(
            parent,
            "FOCUS TIMER",
            "Independent Stopwatch"
        )

        self.clock = CountdownLabel(parent)
        self.clock.pack(pady=(10, 20))

        buttons = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )
        buttons.pack(fill="x", padx=22)

        self.toggle = MissionButton(
            buttons,
            "Start Focus",
            self.toggle_timer
        )
        self.toggle.pack(
            side="left",
            expand=True,
            fill="x",
            padx=(0, 6)
        )

        self.reset = MissionButton(
            buttons,
            "Reset",
            self.reset_timer
        )
        self.reset.pack(
            side="left",
            expand=True,
            fill="x",
            padx=(6, 0)
        )

        self.refresh()

    def toggle_timer(self):

        if self.timer.running:
            self.timer.stop()
        else:
            self.timer.start()

        self.refresh()

    def reset_timer(self):

        self.timer.reset()

        self.refresh()

    def refresh(self):

        self.clock.set(
            self.timer.elapsed()
        )

        self.toggle.configure(
            text="Stop Focus" if self.timer.running else "Start Focus"
        )

        self.clock.after(
            UI_REFRESH,
            self.refresh,
        )


# ==========================================================
# PROGRESS CARD
# ==========================================================

class ProgressCard:

    def __init__(self, parent, controller, detailed=False):

        self.controller = controller
        self.detailed = detailed

        SectionHeader(
            parent,
            "ACCOUNTABILITY",
            "Today's Statistics"
        )

        self.progress = MissionProgress(parent)
        self.progress.pack(
            fill="x",
            padx=24,
            pady=(8, 14)
        )

        self.summary = ctk.CTkLabel(
            parent,
            text="",
            font=BODY,
            text_color=TEXT,
            justify="left",
        )

        self.summary.pack(
            padx=24,
            anchor="w"
        )

        if detailed:

            self.planned = MetricTile(
                parent,
                "Planned Time",
                "0h"
            )
            self.planned.pack(
                fill="x",
                padx=20,
                pady=5
            )

            self.completed = MetricTile(
                parent,
                "Completed",
                "0h"
            )
            self.completed.pack(
                fill="x",
                padx=20,
                pady=5
            )

        self.refresh()

    def refresh(self):

        percent = self.controller.daily_completion()

        self.progress.set(
            percent / 100
        )

        self.summary.configure(
            text=(
                f"Completed {percent}% "
                "of today's planned work."
            )
        )

        if self.detailed:

            planned = self.controller.total_planned_seconds() // 3600
            completed = self.controller.completed_seconds() // 3600

            self.planned.set(
                f"{planned} h"
            )

            self.completed.set(
                f"{completed} h"
            )

        self.progress.after(
            UI_REFRESH,
            self.refresh,
        )


# ==========================================================
# INSIGHT / ADVISOR CARD
# ==========================================================

class InsightCard:

    def __init__(self, parent, controller, football_callback):

        self.controller = controller
        self.football_callback = football_callback

        SectionHeader(
            parent,
            "MISSION ADVISOR",
            "Recommendations"
        )

        self.title = ctk.CTkLabel(
            parent,
            text="Stay Focused",
            font=MISSION_FONT,
            text_color=TEXT,
            wraplength=320,
            justify="center",
        )

        self.title.pack(
            pady=(10, 8)
        )

        self.message = ctk.CTkLabel(
            parent,
            text="",
            font=BODY,
            text_color=SUBTEXT,
            wraplength=320,
            justify="left",
        )

        self.message.pack(
            padx=20,
            pady=(0, 20),
        )

        self.button = MissionButton(
            parent,
            "Review Recommendation",
            self.open_recommendation,
        )

        self.button.pack(
            fill="x",
            padx=24,
            pady=(0, 18),
        )

        self.refresh()

    def open_recommendation(self):

        if self.controller.should_prompt_football():

            self.football_callback()

    def refresh(self):

        title, message, tip = recommendation(
            self.controller
        )

        self.title.configure(
            text=title
        )

        self.message.configure(
            text=f"{message}\n\n{tip}"
        )

        if self.controller.should_prompt_football():

            self.button.configure(
                text="Football Decision"
            )

        else:

            self.button.configure(
                text="No Action Required"
            )

        self.title.after(
            UI_REFRESH,
            self.refresh,
        )


# ==========================================================
# CANCELLED ACTIVITIES CARD
# ==========================================================

class CancelledActivitiesCard:

    def __init__(self, parent, controller):

        self.controller = controller

        self.frame = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )

        self.frame.pack(
            side="bottom",
            fill="x",
            padx=16,
            pady=(8, 18),
        )

        ctk.CTkLabel(
            self.frame,
            text="Cancelled Activities",
            font=("Helvetica", 14, "bold"),
            text_color=TEXT,
        ).pack(
            anchor="w",
            padx=14,
            pady=(12, 8),
        )

        self.body = ctk.CTkFrame(
            self.frame,
            fg_color="transparent",
        )

        self.body.pack(
            fill="x",
            padx=10,
            pady=(0, 10),
        )

        self.refresh()

    def refresh(self):

        for widget in self.body.winfo_children():
            widget.destroy()

        cancelled = self.controller.cancelled_activities()

        if not cancelled:

            ctk.CTkLabel(
                self.body,
                text="No cancelled activities",
                font=BODY,
                text_color=SUBTEXT,
            ).pack(
                pady=6,
            )

        else:

            for activity in cancelled:

                row = ctk.CTkFrame(
                    self.body,
                    fg_color=CARD_INSET,
                    corner_radius=8,
                )

                row.pack(
                    fill="x",
                    pady=3,
                )

                ctk.CTkLabel(
                    row,
                    text=activity.name,
                    anchor="w",
                    font=("Helvetica", 12, "bold"),
                    text_color=TEXT,
                ).pack(
                    side="left",
                    padx=10,
                    pady=8,
                )

                ctk.CTkButton(
                    row,
                    text="Restore",
                    width=80,
                    height=28,
                    fg_color=ACCENT,
                    hover_color=ACCENT_DARK,
                    command=lambda aid=activity.id: self.restore(aid),
                ).pack(
                    side="right",
                    padx=8,
                    pady=6,
                )

        self.frame.after(
            UI_REFRESH,
            self.refresh,
        )

    def restore(self, activity_id):

        self.controller.restore(activity_id)