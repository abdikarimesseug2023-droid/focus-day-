"""
Mission Control Cards

Presentation layer only.

Cards never mutate application state directly.
"""

from datetime import datetime

import customtkinter as ctk

from dialogs import activity_controls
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
            pady=(0, 18)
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

        self.action = MissionButton(
            parent,
            "Start Session",
            self.action_pressed
        )

        self.action.pack(
            padx=30,
            fill="x",
            pady=(0, 18)
        )

        self.activity = None

        self.refresh()

    def action_pressed(self):

        if self.activity is None:
            return

        running = self.controller.running()

        if running and running.id == self.activity.id:

            self.controller.end(
                self.activity.id
            )

        else:

            self.controller.start(
                self.activity.id
            )

        self.refresh()

    def refresh(self):

        self.controller.refresh()

        self.activity = self.controller.current()

        if self.activity is None:

            self.name.configure(
                text="Free Time"
            )

            self.status.configure(
                text="FREE"
            )

            self.countdown.set(0)

            self.progress.set(0)

            self.percent.configure(
                text=""
            )

            self.action.configure(
                state="disabled"
            )

        else:

            self.name.configure(
                text=self.activity.name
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

            progress = self.activity.completion

            self.progress.set(
                progress / 100
            )

            self.percent.configure(
                text=f"{progress}% Complete"
            )

            if self.activity.status == "running":

                self.action.configure(
                    text="End Session"
                )

            else:

                self.action.configure(
                    text="Start Session"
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
            pady=12,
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
        )

        self.status = StatusPill(
            self,
            activity.status,
        )

        self.status.grid(
            row=0,
            column=2,
            padx=10,
        )

        self.bind("<Button-1>", self.clicked)
        self.time.bind("<Button-1>", self.clicked)
        self.title.bind("<Button-1>", self.clicked)
        self.status.bind("<Button-1>", self.clicked)

    def clicked(self, event=None):

        activity_controls(
            self,
            self.activity,
            self.controller,
        )

    def refresh(self):

        activity = self.activity

        self.status.configure(
            text=activity.status.upper()
        )

        if activity.status == "running":

            self.configure(
                fg_color=CARD_HOVER
            )

        elif activity.status == "completed":

            self.configure(
                fg_color=GREEN_DARK
            )

        elif activity.status == "missed":

            self.configure(
                fg_color="#332321"
            )

        else:

            self.configure(
                fg_color=CARD_INSET
            )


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
           