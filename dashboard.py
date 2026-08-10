import customtkinter as ctk
from datetime import datetime

from cards import (
    CancelledActivitiesCard,
    ClockCard,
    MissionCard,
    DailyGoalsCard,
    FocusTimerCard,
    InsightCard,
    AddActivityCard,
    ProgressCard,
    TimelineCard,
)
from dialogs import ask_football, ask_add_activity
from notifications import notify
from state import DayController
from focus_timer import FocusTimer
from theme import (
    BACKGROUND,
    BORDER,
    CARD,
    CARD_WIDTH,
    ROW1_HEIGHT,
    ROW2_HEIGHT,
    ROW3_HEIGHT,
    SUBTEXT,
    TEXT,
    WIDE_ROW_HEIGHT,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


class Dashboard(ctk.CTk):
    """
    Mission Control — single fixed 1280x800 dashboard.

    The root window is deliberately fixed. Card geometry is fixed by
    theme.py, and child content must fit inside its card rather than
    changing the dashboard geometry.
    """

    def __init__(self):
        # Keep the native macOS window hidden while Tk builds the complete
        # dashboard. This prevents the initial tiny native window from being
        # displayed while child widgets are still negotiating geometry.
        super().__init__()

        self.title("Focus Day — Mission Control")
        self.resizable(False, False)
        self.configure(fg_color=BACKGROUND)

        self.controller = DayController()
        self.focus_timer = FocusTimer()

        self.football_reminder_sent = False
        self.football_done_sent = False

        # The root owns the full dashboard canvas.
        self.grid_columnconfigure(0, weight=0, minsize=WINDOW_WIDTH)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=0, minsize=WINDOW_HEIGHT - 90)

        self.withdraw()

        self.build_layout()

        # Finish all child geometry calculations while the native window
        # is hidden. Then map the window at the requested size.
        self.update_idletasks()

        width = int(WINDOW_WIDTH)
        height = int(WINDOW_HEIGHT)

        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        # macOS reserves space for the menu bar/dock. Keep the requested
        # 1280x800 canvas, but position it so the top-left is visible.
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - min(height, screen_h)) // 2)

        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(width, height)
        self.maxsize(width, height)

        self.deiconify()
        self.update_idletasks()

        # Reassert the geometry once after mapping. There is no resize
        # callback and no continuous geometry feedback loop.
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.update_header()

    def _set_fixed_geometry(self):
        """Set the one fixed dashboard geometry without dynamic resizing."""
        width = int(WINDOW_WIDTH)
        height = int(WINDOW_HEIGHT)

        self.resizable(False, False)
        self.geometry(f"{width}x{height}")

    # ------------------------------------------------------------
    # Card frame helper - the containment boundary.
    # ------------------------------------------------------------

    def card_frame(
        self,
        parent,
        row,
        column,
        width,
        height,
        rowspan=1,
        columnspan=1,
    ):
        frame = ctk.CTkFrame(
            parent,
            width=width,
            height=height,
            fg_color=CARD,
            corner_radius=14,
            border_width=1,
            border_color=BORDER,
        )

        frame.grid(
            row=row,
            column=column,
            rowspan=rowspan,
            columnspan=columnspan,
            padx=6,
            pady=6,
            sticky="n",
        )

        # Hard boundary: children cannot resize this card.
        frame.grid_propagate(False)
        frame.pack_propagate(False)

        return frame

    def build_layout(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=16,
            pady=(12, 4),
        )
        header.grid_columnconfigure(0, weight=1)

        self.header_date = ctk.CTkLabel(
            header,
            text=datetime.now().strftime("▣  %A, %d %B"),
            font=("Helvetica", 15, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.header_date.grid(row=0, column=0, sticky="w")

        self.header_greeting = ctk.CTkLabel(
            header,
            text="☀  Stay Focused 🚀",
            font=("Helvetica", 11),
            text_color=SUBTEXT,
            anchor="e",
        )
        self.header_greeting.grid(row=0, column=1, sticky="e")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(
            row=1,
            column=0,
            sticky="n",
            padx=6,
            pady=(0, 6),
        )

        for col in range(3):
            content.grid_columnconfigure(
                col,
                weight=0,
                minsize=CARD_WIDTH,
            )

        ClockCard(
            self.card_frame(
                content,
                0,
                0,
                CARD_WIDTH,
                ROW1_HEIGHT,
            )
        )

        timeline_frame = self.card_frame(
            content,
            0,
            1,
            CARD_WIDTH,
            ROW1_HEIGHT + ROW2_HEIGHT + 6,
            rowspan=2,
        )
        self.timeline_card_widget = TimelineCard(
            timeline_frame,
            self.controller,
        )

        AddActivityCard(
            self.card_frame(
                content,
                0,
                2,
                CARD_WIDTH,
                ROW1_HEIGHT,
            ),
            self.controller,
            self.open_add_activity,
        )

        MissionCard(
            self.card_frame(
                content,
                1,
                0,
                CARD_WIDTH,
                ROW2_HEIGHT,
            ),
            self.controller,
        )

        DailyGoalsCard(
            self.card_frame(
                content,
                1,
                2,
                CARD_WIDTH,
                ROW2_HEIGHT,
            ),
            self.controller,
        )

        FocusTimerCard(
            self.card_frame(
                content,
                2,
                0,
                CARD_WIDTH,
                ROW3_HEIGHT,
            ),
            self.focus_timer,
        )

        ProgressCard(
            self.card_frame(
                content,
                2,
                1,
                CARD_WIDTH,
                ROW3_HEIGHT,
            ),
            self.controller,
            detailed=True,
        )

        InsightCard(
            self.card_frame(
                content,
                2,
                2,
                CARD_WIDTH,
                ROW3_HEIGHT,
            ),
            self.controller,
            self.open_football_dialog,
        )

        cancelled_frame = self.card_frame(
            content,
            3,
            0,
            CARD_WIDTH * 3,
            WIDE_ROW_HEIGHT,
            columnspan=3,
        )
        CancelledActivitiesCard(
            cancelled_frame,
            self.controller,
        )

        self.check_notifications()

    def update_header(self):
        if hasattr(self, "header_date"):
            self.header_date.configure(
                text=datetime.now().strftime("▣  %A, %d %B")
            )

            self.header_date.after(
                60000,
                self.update_header,
            )

    # ------------------------------------------------------------
    # Manual review
    # ------------------------------------------------------------

    def open_add_activity(self):
        ask_add_activity(
            self,
            self.controller,
            self.refresh_timeline_after_add,
        )

    def refresh_timeline_after_add(self):
        if hasattr(self, "timeline_card_widget"):
            self.timeline_card_widget.build()

    def open_football_dialog(self):
        if self.controller.should_prompt_football():
            ask_football(
                self,
                self.controller.daily_completion(),
                self.controller.football_recommendation(),
                self.resolve_football,
            )

    def resolve_football(self, play):
        self.controller.resolve_football(play)

    # ------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------

    def check_notifications(self):
        football = next(
            (
                activity
                for activity in self.controller.activities
                if activity.name.lower() == "football"
            ),
            None,
        )

        if football is not None:

            if (
                not self.football_reminder_sent
                and self.controller.should_prompt_football()
            ):
                notify(
                    "Focus Day — Time to Decide",
                    f"Recommended: {self.controller.football_recommendation()}. "
                    f"Football was scheduled for {football.planned_start}.",
                )

                self.football_reminder_sent = True

            if (
                not self.football_done_sent
                and football.status == "completed"
            ):
                notify(
                    "Focus Day — Session Complete",
                    "Football is marked complete. Nice work.",
                )

                self.football_done_sent = True

        self.after(30000, self.check_notifications)