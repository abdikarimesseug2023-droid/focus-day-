"""
Focus Day UI Toolkit

Reusable interface components for Mission Control.

No business logic belongs here.
Only presentation.

LAYOUT CONTRACT (read before editing)
--------------------------------------
Every widget here is used inside a card whose FRAME has a
fixed width/height and grid_propagate(False) (see
dashboard.py: Dashboard.card()). That means a card's size
never changes because of what's inside it - content must
adapt to the frame, never the other way around.

Because card sizes are fixed, no widget in this file needs
to keep measuring its own width at runtime to decide how
to render. That pattern - binding <Configure>, using the
freshly-measured width to change a font/size, which changes
the widget's own footprint, which fires another <Configure>
event - is what produced the earlier resize feedback loop
(and the runaway CPU use). It has been removed. Font sizes
here are picked once, from the known fixed CARD_WIDTH in
theme.py, not from a live measurement.

The one exception is SegmentedProgressBar, which redraws
its canvas *contents* on <Configure> - that's safe because
drawing inside a canvas never changes the canvas's own
requested size, so it can't feed back into another resize.
"""

import textwrap

import tkinter as tk
import customtkinter as ctk

from theme import *


# ==========================================================
# TEXT FITTING
#
# Deterministic, one-shot text fitting: wrap to a known
# character width, then hard-truncate with an ellipsis if
# it still doesn't fit in the allowed number of lines. This
# is the second line of defense (wraplength on the label is
# the first) so a card can never be pushed taller than its
# fixed frame by an unusually long activity name or advisor
# message.
# ==========================================================

def fit_text(text, width_chars, max_lines=2):
    text = (text or "").strip()

    if not text:
        return ""

    wrapped = textwrap.wrap(text, width=width_chars) or [""]

    if len(wrapped) <= max_lines:
        return "\n".join(wrapped)

    kept = wrapped[:max_lines]
    last = kept[-1].rstrip()

    if len(last) > width_chars - 1:
        last = last[: width_chars - 1].rstrip()

    kept[-1] = last + "…"

    return "\n".join(kept)


# ==========================================================
# SECTION HEADER
# ==========================================================

class SectionHeader(ctk.CTkFrame):

    def __init__(self, parent, title, subtitle=None):

        super().__init__(
            parent,
            fg_color="transparent"
        )

        self.pack(fill="x", padx=8, pady=(7, 4))

        left = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        left.pack(side="left", fill="x", expand=True)

        self.title_label = ctk.CTkLabel(
            left,
            text=title,
            font=CARD_TITLE,
            text_color=TEXT,
            anchor="w",
            justify="left",
            wraplength=CARD_TEXT_WIDTH,
        )
        self.title_label.pack(anchor="w", fill="x")

        if subtitle:

            self.subtitle_label = ctk.CTkLabel(
                left,
                text=subtitle,
                font=TINY,
                text_color=SUBTEXT,
                anchor="w",
                justify="left",
                wraplength=CARD_TEXT_WIDTH,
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

            height=16,

            corner_radius=8,

            fg_color=color,

            text_color="white",

            padx=5,

            font=("Helvetica", 9, "bold"),

            anchor="center",

            justify="center",

            wraplength=120,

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

            corner_radius=10

        )

        ctk.CTkLabel(
            self,
            text=label,
            text_color=SUBTEXT,
            font=TINY,
            anchor="center",
            justify="center",
            wraplength=120,
        ).pack(
            fill="x",
            padx=4,
            pady=(4, 0),
        )

        self.value = ctk.CTkLabel(
            self,
            text=value,
            font=("Helvetica", 12, "bold"),
            text_color=color,
            anchor="center",
            justify="center",
            wraplength=120,
        )
        self.value.pack(
            fill="x",
            padx=4,
            pady=(0, 4),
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

            height=10,

            corner_radius=5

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
#
# Safe to redraw on <Configure>: drawing inside a canvas does
# not change the canvas's own requested size, so this cannot
# feed back into another resize event (unlike changing a
# label's font, see CountdownLabel below).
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

        size=70,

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

            width=6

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

            width=6

        )

        self.create_text(

            self.size/2,

            self.size/2,

            text=f"{self.value}%",

            fill=TEXT,

            font=("Helvetica",11,"bold")

        )


# ==========================================================
# COUNTDOWN LABEL
#
# Font size is fixed at construction time from the known,
# unchanging CARD_WIDTH - it is never recomputed from a live
# widget measurement. That's a deliberate change from the
# previous version: a <Configure>-driven font resize here
# was the most likely source of the earlier feedback loop,
# since changing a label's font changes its own requested
# size, which can retrigger <Configure> on itself and its
# container. With fixed-size card frames (grid_propagate
# False) there is nothing to react to - the size is simply
# right the first time.
# ==========================================================

class CountdownLabel(ctk.CTkLabel):

    def __init__(self, parent, font_size=18):

        super().__init__(
            parent,
            text="00:00:00",
            font=("Helvetica", font_size, "bold"),
            text_color=TEXT,
            anchor="center",
            justify="center",
        )

    def set(self, seconds):

        hours = seconds // 3600

        minutes = (seconds % 3600) // 60

        secs = seconds % 60

        self.configure(
            text=f"{hours:02}:{minutes:02}:{secs:02}"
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

            height=22,

            corner_radius=8,

            fg_color=ACCENT,

            hover_color=ACCENT_DARK,

            font=("Helvetica",8,"bold")

        )