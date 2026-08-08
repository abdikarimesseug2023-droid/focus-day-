import customtkinter as ctk
from datetime import datetime

from cards import (
    CancelledActivitiesCard,
    ClockCard,
    MissionCard,
    DailyGoalsCard,
    FocusTimerCard,
    InsightCard,
    NextCard,
    ProgressCard,
    TimelineCard,
)
from dialogs import ask_football
from state import DayController
from focus_timer import FocusTimer
from theme import ACCENT, ACCENT_DARK, BACKGROUND, BORDER, CARD, CARD_HOVER, SIDEBAR, SUBTEXT, TEXT


class Dashboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Focus Day — Mission Control")
        self.geometry("1540x970")
        self.minsize(1080, 700)
        self.configure(fg_color=BACKGROUND)
        self.controller = DayController()
        self.focus_timer = FocusTimer()
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=4, minsize=370)
        self.grid_columnconfigure(2, weight=4, minsize=380)
        self.grid_columnconfigure(3, weight=4, minsize=365)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=2)
        self.grid_rowconfigure(2, weight=4)
        self.grid_rowconfigure(3, weight=3)
        self.build_layout()
        self.update_header()

    def card(self, row, column, rowspan=1):
        frame = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        frame.grid(row=row, column=column, rowspan=rowspan, padx=8, pady=8, sticky="nsew")
        return frame

    def build_layout(self):
        self.build_sidebar()
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=1, columnspan=3, sticky="ew", padx=22, pady=(20, 5))
        self.header_date = ctk.CTkLabel(
            header,
            text=datetime.now().strftime("▣  %A, %d %B %Y"),
            font=("Helvetica", 21, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.header_date.pack(side="left", fill="x", expand=True)

        self.header_greeting = ctk.CTkLabel(
            header,
            text="☀  Good Morning!     ◷  Stay Focused 🚀",
            font=("Helvetica", 14),
            text_color=SUBTEXT,
            anchor="e",
            justify="right",
            wraplength=360,
        )
        self.header_greeting.pack(side="right")

        ClockCard(self.card(1, 1))
        self.timeline_card = self.card(1, 2, rowspan=2)
        TimelineCard(self.timeline_card, self.controller)
        NextCard(self.card(1, 3), self.controller)
        MissionCard(self.card(2, 1), self.controller)
        DailyGoalsCard(self.card(2, 3), self.controller)
        FocusTimerCard(self.card(3, 1), self.focus_timer)
        ProgressCard(self.card(3, 2), self.controller, detailed=True)
        InsightCard(self.card(3, 3), self.controller, self.show_football_decision)
        self.check_evening_decision()

    def build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=244, fg_color=SIDEBAR, corner_radius=0, border_width=1, border_color=BORDER)
        sidebar.grid(row=0, column=0, rowspan=4, sticky="nsew")
        sidebar.grid_propagate(False)
        ctk.CTkLabel(sidebar, text="◷  Focus Day", font=("Helvetica", 22, "bold"), text_color=ACCENT).pack(anchor="w", padx=28, pady=(58, 25))
        self.nav_buttons = []
        for index, (icon, label) in enumerate((("▦", "Dashboard"), ("◎", "Focus Timer"), ("▥", "Goals"), ("□", "Calendar"), ("▥", "Statistics"), ("⚙", "Settings"))):
            button = ctk.CTkButton(sidebar, text=f" {icon}    {label}", anchor="w", height=52, corner_radius=8,
                                   font=("Helvetica", 15, "bold" if index == 0 else "normal"), text_color=TEXT,
                                   fg_color=ACCENT_DARK if index == 0 else "transparent", hover_color=CARD_HOVER,
                                   command=lambda selected=index: self.set_active_nav(selected))
            button.pack(fill="x", padx=13, pady=3)
            self.nav_buttons.append(button)
        quote = ctk.CTkFrame(sidebar, fg_color=CARD, corner_radius=11, border_width=1, border_color=BORDER)
        quote.pack(side="bottom", fill="x", padx=18, pady=(10, 24))
        ctk.CTkLabel(quote, text='“\nThe future depends\non what you do today.', justify="center", font=("Helvetica", 14), text_color=SUBTEXT).pack(pady=(10, 4))
        ctk.CTkLabel(quote, text="— Aristotle", font=("Helvetica", 11), text_color=ACCENT).pack(pady=(0, 12))
        CancelledActivitiesCard(sidebar, self.controller)

    def update_header(self):
        if hasattr(self, "header_date"):
            self.header_date.configure(
                text=datetime.now().strftime("▣  %A, %d %B %Y")
            )

        if hasattr(self, "header_date"):
            self.header_date.after(
                60000,
                self.update_header,
            )

    def set_active_nav(self, selected):
        for index, button in enumerate(self.nav_buttons):
            button.configure(fg_color=ACCENT_DARK if index == selected else "transparent",
                             font=("Helvetica", 15, "bold" if index == selected else "normal"))

    def show_football_decision(self):
        if not self.controller.football_prompted:
            ask_football(self, self.controller.daily_completion(), self.controller.football_recommendation(), self.resolve_football)

    def resolve_football(self, play):
        self.controller.resolve_football(play)

    def check_evening_decision(self):
        if self.controller.should_prompt_football():
            self.show_football_decision()
        self.after(30000, self.check_evening_decision)