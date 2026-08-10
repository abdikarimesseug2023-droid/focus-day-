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
    fit_text,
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
            pady=(4, 1)
        )

        self.date = ctk.CTkLabel(
            parent,
            text="",
            font=SMALL,
            text_color=SUBTEXT,
            wraplength=CARD_TEXT_WIDTH,
        )

        self.date.pack(
            pady=(0, 4)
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
    """Shows the current mission with only its progress line."""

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
            wraplength=CARD_TEXT_WIDTH,
            justify="center"
        )

        self.name.pack(
            padx=8,
            pady=(1, 2)
        )

        self.status = StatusPill(
            parent,
            "planned"
        )

        self.status.pack(
            pady=(0, 6)
        )

        self.countdown = CountdownLabel(
            parent,
            font_size=18,
        )

        self.countdown.pack(
            pady=(0, 2)
        )

        self.overtime_label = ctk.CTkLabel(
            parent,
            text="",
            font=TINY,
            text_color=BLUE,
        )

        self.overtime_label.pack(
            pady=(0, 4)
        )

        # Keep only the mission progress line.
        self.progress = MissionProgress(parent)
        self.progress.pack(
            fill="x",
            padx=16
        )

        self.activity = None
        self.refresh()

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

        else:

            self.name.configure(
                text=fit_text(self.activity.name, width_chars=22, max_lines=2)
            )

            self.status.configure(
                text=self.activity.status.upper()
            )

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

            progress = self.controller.live_completion_percent(
                self.activity
            )

            self.progress.set(
                progress / 100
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
            padx=3,
            pady=4,
        )

        # Two-line layout: time + status pill share the top line
        # (they're both short, fixed-width tokens), the activity
        # name gets its own full-width line below so a long name
        # never has to fight the pill for horizontal space. This
        # is what keeps "time + name + status pill" inside a
        # timeline row at the compact card width - a single-line
        # layout doesn't leave enough room for all three.
        top_row = ctk.CTkFrame(self, fg_color="transparent")

        top_row.pack(
            fill="x",
            padx=8,
            pady=(7, 2),
        )

        self.time = ctk.CTkLabel(
            top_row,
            text=f"{activity.planned_start}",
            font=SMALL,
            text_color=SUBTEXT,
            anchor="w",
        )

        self.time.pack(side="left")

        self.status = StatusPill(
            top_row,
            activity.status,
        )

        self.status.pack(side="right")

        self.title = ctk.CTkLabel(
            self,
            text=fit_text(
                (activity.name + (" 📝" if activity.notes else "")),
                width_chars=32,
                max_lines=1,
            ),
            anchor="w",
            font=BODY_BOLD,
            text_color=TEXT,
            wraplength=CARD_TEXT_WIDTH,
            justify="left",
        )

        self.title.pack(
            fill="x",
            padx=8,
            pady=(0, 4),
        )

        self.bar = SegmentedProgressBar(
            self,
            height=6,
        )

        self.bar.pack(
            fill="x",
            padx=8,
            pady=(0, 7),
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

        self.title.configure(
            text=fit_text(
                (activity.name + (" 📝" if activity.notes else "")),
                width_chars=32,
                max_lines=1,
            )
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

        activities = self.controller.timeline_activities()
        activity_signature = tuple(
            activity.id for activity in activities
        )

        # Added/restored/cancelled activities change the timeline set.
        # Rebuild only when that set/order changes, so normal clock ticks
        # do not cause visible blinking.
        if activity_signature != getattr(self, "_activity_signature", None):
            self._activity_signature = activity_signature
            self.build()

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

class AddActivityCard:

    def __init__(self, parent, controller, add_callback):

        self.controller = controller
        self.add_callback = add_callback

        SectionHeader(
            parent,
            "ADD ACTIVITY",
            None,
        )

        self.info = ctk.CTkLabel(
            parent,
            text=fit_text(
                "Add a task and choose how long it repeats.",
                width_chars=30,
                max_lines=2,
            ),
            font=BODY,
            text_color=SUBTEXT,
            wraplength=CARD_TEXT_WIDTH,
            justify="center",
        )
        self.info.pack(
            fill="x",
            padx=10,
            pady=(10, 8),
        )

        self.button = MissionButton(
            parent,
            "Add Activity",
            self.add_callback,
        )
        self.button.pack(
            fill="x",
            padx=10,
            pady=(4, 10),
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
            font=BODY_BOLD,
            text_color=SUBTEXT,
            wraplength=CARD_TEXT_WIDTH,
        )
        self.day_label.pack(pady=(0, 4))

        self.textbox = ctk.CTkTextbox(
            parent,
            fg_color=CARD_INSET,
            text_color=TEXT,
            border_width=1,
            border_color=DIVIDER,
            corner_radius=8,
            font=SMALL,
            wrap="word",
        )
        self.textbox.pack(
            fill="both",
            expand=True,
            padx=6,
            pady=(0, 6),
        )

        self.textbox.bind("<KeyRelease>", self._save)
        self.textbox.bind("<Return>", self._number_next_line)

        navigation = ctk.CTkFrame(
            parent,
            fg_color="transparent",
        )
        navigation.pack(
            fill="x",
            padx=10,
            pady=(0, 8),
        )

        self.previous_button = ctk.CTkButton(
            navigation,
            text="←",
            width=24,
            height=22,
            corner_radius=6,
            fg_color=CARD_INSET,
            hover_color=CARD_HOVER,
            text_color=TEXT,
            font=SMALL,
            command=self.previous_day,
        )
        self.previous_button.pack(side="left")

        self.today_button = ctk.CTkButton(
            navigation,
            text="Today",
            height=22,
            corner_radius=6,
            fg_color=ACCENT,
            hover_color=ACCENT_DARK,
            text_color="white",
            font=SMALL,
            command=self.go_today,
        )
        self.today_button.pack(side="left", expand=True, fill="x", padx=4)

        self.next_button = ctk.CTkButton(
            navigation,
            text="→",
            width=24,
            height=22,
            corner_radius=6,
            fg_color=CARD_INSET,
            hover_color=CARD_HOVER,
            text_color=TEXT,
            font=SMALL,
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

        self.clock = CountdownLabel(parent, font_size=18)
        self.clock.pack(pady=(6, 8))

        buttons = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )
        buttons.pack(fill="x", padx=12)

        self.toggle = MissionButton(
            buttons,
            "Start Focus",
            self.toggle_timer
        )
        self.toggle.pack(
            side="left",
            expand=True,
            fill="x",
            padx=(0, 4)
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
            padx=(4, 0)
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
            padx=14,
            pady=(2, 4)
        )

        self.summary = ctk.CTkLabel(
            parent,
            text="",
            font=SMALL,
            text_color=TEXT,
            justify="left",
            wraplength=CARD_TEXT_WIDTH,
        )

        self.summary.pack(
            padx=14,
            anchor="w"
        )

        if detailed:

            metrics_row = ctk.CTkFrame(
                parent,
                fg_color="transparent",
            )
            metrics_row.pack(
                fill="x",
                padx=10,
                pady=(2, 3),
            )

            metrics_row.grid_columnconfigure(0, weight=1, uniform="metric")
            metrics_row.grid_columnconfigure(1, weight=1, uniform="metric")

            self.planned = MetricTile(
                metrics_row,
                "Planned Time",
                "0h",
            )
            self.planned.grid(
                row=0,
                column=0,
                sticky="ew",
                padx=(0, 3),
            )

            self.completed = MetricTile(
                metrics_row,
                "Completed",
                "0h",
            )
            self.completed.grid(
                row=0,
                column=1,
                sticky="ew",
                padx=(3, 0),
            )

        self.refresh()

    def refresh(self):

        percent = self.controller.daily_completion()

        self.progress.set(
            percent / 100
        )

        self.summary.configure(
            text=fit_text(
                f"Completed {percent}% of today's planned work.",
                width_chars=38,
                max_lines=2,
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

        SectionHeader(
            parent,
            "COMING UP",
            None,
        )

        self.name = ctk.CTkLabel(
            parent,
            text="No upcoming activity",
            font=MISSION_FONT,
            text_color=TEXT,
            wraplength=CARD_TEXT_WIDTH,
            justify="center",
        )
        self.name.pack(
            fill="x",
            padx=8,
            pady=(18, 5),
        )

        self.minutes = ctk.CTkLabel(
            parent,
            text="",
            font=BODY_BOLD,
            text_color=SUBTEXT,
            wraplength=CARD_TEXT_WIDTH,
            justify="center",
        )
        self.minutes.pack(
            fill="x",
            padx=8,
            pady=(0, 8),
        )

        self.refresh()

    def refresh(self):

        activity = self.controller.next_activity()

        if activity is None:
            self.name.configure(text="No more activities")
            self.minutes.configure(text="")
        else:
            self.name.configure(
                text=fit_text(
                    activity.name,
                    width_chars=30,
                    max_lines=2,
                )
            )

            now = datetime.now()
            start_dt = self.controller._today_time(activity.planned_start)
            minutes = max(0, int((start_dt - now).total_seconds()) // 60)

            self.minutes.configure(
                text=f"{minutes} min"
            )

        self.name.after(
            UI_REFRESH,
            self.refresh,
        )




# ==========================================================
# CANCELLED ACTIVITIES CARD
# ==========================================================

class CancelledActivitiesCard:

    def __init__(self, parent, controller):

        self.controller = controller
        self._rendered_ids = None

        self.frame = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )

        self.frame.pack(
            fill="both",
            expand=True,
            padx=4,
            pady=4,
        )

        self.header = ctk.CTkLabel(
            self.frame,
            text="Cancelled Activities",
            font=BODY_BOLD,
            text_color=TEXT,
            anchor="w",
        )
        self.header.pack(
            anchor="w",
            padx=14,
            pady=(8, 4),
        )

        self.body = ScrollCard(
            self.frame,
        )
        self.body.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 8),
        )

        self.refresh()

    def refresh(self):

        cancelled = self.controller.cancelled_activities()
        ids = tuple(activity.id for activity in cancelled)

        # Critical anti-blink fix:
        # do not destroy and recreate the list every second.
        # Rebuild only when the cancelled-activity set actually changes.
        if ids != self._rendered_ids:
            self._rendered_ids = ids

            self.header.configure(
                text=f"Cancelled Activities  •  {len(cancelled)}"
            )

            for widget in self.body.winfo_children():
                widget.destroy()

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
                for index, activity in enumerate(cancelled, start=1):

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
                        text=fit_text(
                            f"{index}. {activity.name}",
                            width_chars=30,
                            max_lines=1,
                        ),
                        anchor="w",
                        font=BODY_BOLD,
                        text_color=TEXT,
                    ).pack(
                        side="left",
                        padx=10,
                        pady=6,
                        fill="x",
                        expand=True,
                    )

                    ctk.CTkButton(
                        row,
                        text="Restore",
                        width=58,
                        height=22,
                        font=SMALL,
                        fg_color=ACCENT,
                        hover_color=ACCENT_DARK,
                        command=lambda aid=activity.id: self.restore(aid),
                    ).pack(
                        side="right",
                        padx=8,
                        pady=5,
                    )

        self.frame.after(
            UI_REFRESH,
            self.refresh,
        )

    def restore(self, activity_id):

        self.controller.restore(activity_id)