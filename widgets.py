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

        ctk.CTkLabel(
            left,
            text=title,
            font=CARD_TITLE,
            text_color=TEXT
        ).pack(anchor="w")

        if subtitle:

            ctk.CTkLabel(
                left,
                text=subtitle,
                font=("Helvetica",11),
                text_color=SUBTEXT
            ).pack(anchor="w")


# ==========================================================
# STATUS PILL
# ==========================================================

class StatusPill(ctk.CTkLabel):

    COLORS = {

        "running": GREEN,

        "planned": ACCENT,

        "waiting": YELLOW,

        "completed": GREEN,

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

            padx=14,

            font=("Helvetica",11,"bold")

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

            font=("Helvetica",22,"bold"),

            text_color=color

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

            font=("Helvetica",30,"bold"),

            text_color=TEXT

        )

    def set(self,seconds):

        hours=seconds//3600

        minutes=(seconds%3600)//60

        secs=seconds%60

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

            height=42,

            corner_radius=10,

            fg_color=ACCENT,

            hover_color=ACCENT_DARK,

            font=("Helvetica",14,"bold")

        )