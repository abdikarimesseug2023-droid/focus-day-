"""
Focus Day UI Toolkit

Reusable interface components for Mission Control.

No business logic belongs here.
Only presentation.
"""

import tkinter as tk
import customtkinter as ctk

from theme import *


# ==========================================================
# SECTION HEADER
# ==========================================================

class SectionHeader(ctk.CTkFrame):

    def __init__(self, parent, title, subtitle=None):

        super().__init__(
            parent,
            fg_color="transparent"
        )

        self.pack(fill="x", padx=20, pady=(18, 10))

        left = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        left.pack(side="left")

        self.title_label = ctk.CTkLabel(
            left,
            text=title,
            font=CARD_TITLE,
            text_color=TEXT,
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self.title_label.pack(anchor="w", fill="x")

        if subtitle:

            self.subtitle_label = ctk.CTkLabel(
                left,
                text=subtitle,
                font=("Helvetica", 11),
                text_color=SUBTEXT,
                anchor="w",
                justify="left",
                wraplength=320,
            )
            self.subtitle_label.pack(anchor="w", fill="x")


# ==========================================================
# STATUS PILL
# ==========================================================

class StatusPill(ctk.CTkLabel):

    COLORS = {

        "running": GREEN,

        "planned": ACCENT,

        "waiting": YELLOW,

        "completed": GREEN,

        "recovered": YELLOW,

        "missed": RED,

        "cancelled": MUTED,

        "recovery": ACCENT,

    }

    def __init__(self, parent, text):

        color = self.COLORS.get(
            text.lower(),
            ACCENT
        )

        super().__init__(

            parent,

            text=text.upper(),

            height=28,

            corner_radius=14,

            fg_color=color,

            text_color="white",

            padx=10,

            font=("Helvetica", 11, "bold"),

            anchor="center",

            justify="center",

            wraplength=150,

        )


# ==========================================================
# DIVIDER
# ==========================================================

class Divider(ctk.CTkFrame):

    def __init__(self,parent):

        super().__init__(

            parent,

            height=1,

            fg_color=DIVIDER

        )


# ==========================================================
# METRIC TILE
# ==========================================================

class MetricTile(ctk.CTkFrame):

    def __init__(

        self,

        parent,

        label,

        value,

        color=TEXT

    ):

        super().__init__(

            parent,

            fg_color=CARD_INSET,

            corner_radius=12

        )

        ctk.CTkLabel(

            self,

            text=label,

            text_color=SUBTEXT,

            font=("Helvetica",11)

        ).pack(

            pady=(10,0)

        )

        self.value = ctk.CTkLabel(

            self,

            text=value,

            font=("Helvetica", 22, "bold"),

            text_color=color,

            anchor="center",

            justify="center",

            wraplength=220,

        )

        self.value.pack(

            pady=(0,10)

        )

    def set(self,text):

        self.value.configure(

            text=text

        )


# ==========================================================
# PROGRESS BAR
# ==========================================================

class MissionProgress(ctk.CTkProgressBar):

    def __init__(self,parent):

        super().__init__(

            parent,

            progress_color=ACCENT,

            fg_color=CARD_INSET,

            height=12,

            corner_radius=6

        )

        self.set(0)


# ==========================================================
# SEGMENTED PROGRESS BAR
#
# One continuous horizontal bar per activity, showing how its
# logged time splits across scheduled / overtime / recovery
# work, in that chronological order. The whole bar always
# represents 100% of the activity's total logged time so far
# (empty/gray track if nothing has been logged yet).
# ==========================================================

class SegmentedProgressBar(tk.Canvas):

    def __init__(self, parent, height=8):

        super().__init__(
            parent,
            height=height,
            bg=CARD_INSET,
            highlightthickness=0,
        )

        self.height = height

        self._scheduled = 0

        self._overtime = 0

        self._recovery = 0

        self._planned = 0

        self.bind(
            "<Configure>",
            lambda event: self._redraw(event.width),
        )

    def set(self, scheduled_seconds, overtime_seconds, recovery_seconds, planned_seconds=None):
        """
        planned_seconds is the activity's total planned duration -
        the bar always represents that fixed span, not however
        much time has actually been logged. Segments are sized as
        a proportion of planned_seconds and clipped so the bar
        never fills past 100%, even though the underlying seconds
        keep accumulating for statistics elsewhere. If
        planned_seconds is omitted, falls back to the logged total
        (legacy behaviour) so old call sites don't break.
        """

        self._scheduled = max(0, scheduled_seconds)

        self._overtime = max(0, overtime_seconds)

        self._recovery = max(0, recovery_seconds)

        self._planned = (
            max(0, planned_seconds)
            if planned_seconds is not None
            else self._scheduled + self._overtime + self._recovery
        )

        self._redraw(self.winfo_width())

    def _redraw(self, width):

        if width <= 1:
            return

        self.delete("all")

        self.create_rectangle(
            0, 0, width, self.height,
            fill=CARD_INSET,
            outline="",
        )

        planned = self._planned

        if planned <= 0:
            return

        # Clip cumulative displayed time to the planned duration so
        # the filled portion never exceeds 100%, no matter how much
        # overtime/recovery has actually been logged.
        remaining = planned

        x = 0.0

        for value, color in (
            (self._scheduled, GREEN),
            (self._overtime, BLUE),
            (self._recovery, YELLOW),
        ):

            if value <= 0 or remaining <= 0:
                continue

            clipped = min(value, remaining)

            segment_width = clipped / planned * width

            self.create_rectangle(
                x, 0,
                x + segment_width, self.height,
                fill=color,
                outline="",
            )

            x += segment_width

            remaining -= clipped


# ==========================================================
# PROGRESS RING
# ==========================================================

class ProgressRing(tk.Canvas):

    def __init__(

        self,

        parent,

        size=96,

        color=GREEN

    ):

        super().__init__(

            parent,

            width=size,

            height=size,

            bg=CARD,

            highlightthickness=0

        )

        self.size=size

        self.color=color

        self.value=0

        self.draw()

    def set(self,value):

        self.value=max(0,min(100,value))

        self.draw()

    def draw(self):

        self.delete("all")

        pad=9

        self.create_oval(

            pad,

            pad,

            self.size-pad,

            self.size-pad,

            outline=DIVIDER,

            width=8

        )

        self.create_arc(

            pad,

            pad,

            self.size-pad,

            self.size-pad,

            start=90,

            extent=-(self.value*3.6),

            style="arc",

            outline=self.color,

            width=8

        )

        self.create_text(

            self.size/2,

            self.size/2,

            text=f"{self.value}%",

            fill=TEXT,

            font=("Helvetica",15,"bold")

        )


# ==========================================================
# COUNTDOWN LABEL
# ==========================================================

class CountdownLabel(ctk.CTkLabel):

    def __init__(self,parent):

        super().__init__(
            parent,
            text="00:00:00",
            font=("Helvetica", 30, "bold"),
            text_color=TEXT,
            anchor="center",
            justify="center",
        )

        self.bind(
            "<Configure>",
            self._fit_text,
        )

    def set(self,seconds):

        hours=seconds//3600

        minutes=(seconds%3600)//60

        secs=seconds%60

        self.configure(
            text=f"{hours:02}:{minutes:02}:{secs:02}"
        )

        self._fit_text()

    def _fit_text(self, event=None):

        width = max(
            120,
            self.winfo_width() - 20,
        )

        # The normal timer remains large, but shrinks when its
        # containing card becomes narrow instead of escaping it.
        if width < 170:
            size = 20
        elif width < 230:
            size = 24
        elif width < 300:
            size = 27
        else:
            size = 30

        self.configure(
            font=("Helvetica", size, "bold"),
        )


# ==========================================================
# SCROLLABLE CARD
# ==========================================================

class ScrollCard(ctk.CTkScrollableFrame):

    def __init__(self,parent):

        super().__init__(

            parent,

            fg_color="transparent"

        )


# ==========================================================
# PRIMARY BUTTON
# ==========================================================

class MissionButton(ctk.CTkButton):

    def __init__(

        self,

        parent,

        text,

        command

    ):

        super().__init__(

            parent,

            text=text,

            command=command,

            height=42,

            corner_radius=10,

            fg_color=ACCENT,

            hover_color=ACCENT_DARK,

            font=("Helvetica",14,"bold")

        )