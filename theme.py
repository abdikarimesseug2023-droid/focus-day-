"""
Mission Control Design System
"""

# =====================================================
# COLORS
# =====================================================

BACKGROUND = "#070B12"

SIDEBAR = "#0C1119"

CARD = "#121A24"

CARD_INSET = "#0D141D"

CARD_HOVER = "#192535"

BORDER = "#24303D"

DIVIDER = "#1E2935"

TEXT = "#F7F9FC"

SUBTEXT = "#94A3B8"

MUTED = "#5B6676"

ACCENT = "#6D63FF"

ACCENT_DARK = "#4D46D8"

GREEN = "#47D998"

GREEN_DARK = "#173F38"

YELLOW = "#F5C66B"

YELLOW_DARK = "#3F3316"

RED = "#FF6D7A"

BLUE = "#52B6FF"

ORANGE = "#FF9F43"

# =====================================================
# TYPOGRAPHY
#
# Sized for the compact ~1/4-screen Mission Control
# window (see WINDOW_WIDTH / CARD_WIDTH below). Kept as
# named constants, not per-widget literals, so the whole
# dashboard's scale can be tuned from one place without
# touching layout code.
# =====================================================

DISPLAY = ("Helvetica", 20, "bold")

BIG_TIME = ("Helvetica", 19, "bold")

BIG_NUMBER = ("Helvetica", 19, "bold")

MISSION_FONT = ("Helvetica", 15, "bold")

TITLE_FONT = ("Helvetica", 14, "bold")

CARD_TITLE = ("Helvetica", 9, "bold")

BODY_BOLD = ("Helvetica", 10, "bold")

BODY = ("Helvetica", 10)

SMALL = ("Helvetica", 9)

TINY = ("Helvetica", 7)

STAT_FONT = ("Helvetica", 14, "bold")

# =====================================================
# SPACING
# =====================================================

PADDING = 8

CARD_PADDING = 7

SMALL_PADDING = 4

LARGE_PADDING = 16

# =====================================================
# RADII
# =====================================================

CARD_RADIUS = 14

BUTTON_RADIUS = 8

PILL_RADIUS = 12

# =====================================================
# SIZES
# =====================================================

SIDEBAR_WIDTH = 240

HEADER_HEIGHT = 34

BUTTON_HEIGHT = 32

PROGRESS_HEIGHT = 10

# =====================================================
# DASHBOARD GEOMETRY - ONE FIXED WINDOW
#
# Compact mode: sized to roughly 1/4 of a MacBook Air
# screen so the whole dashboard is visible on screen at
# once, with nothing cut off by the screen edge. The window
# is fixed/non-resizable, and every card is a hard-bounded
# frame (see Dashboard.card_frame in dashboard.py) - that
# combination is what actually stops things moving/
# overflowing, independent of the window's size.
#
# Row heights are each row's tallest card's real content
# height (SectionHeader + widgets + padding) plus a small
# ~10px margin - not a big arbitrary buffer - so every card
# fits with zero scrolling for the dashboard as a whole. The
# one exception is Cancelled Activities: how many activities
# get cancelled in a day has no fixed upper bound, so that
# card keeps its own small internal scroll region (like the
# Daily Progress notes box) instead of the whole window
# trying to grow to fit an unbounded worst case.
# =====================================================

WINDOW_WIDTH = 864

WINDOW_HEIGHT = 720

# Fixed width for every card in the 3-column grid. Cards
# use grid_propagate(False) with this width + an explicit
# height, so a card's frame can never grow to fit content
# that's too big for it - content must wrap/shrink/
# truncate to fit instead.
CARD_WIDTH = 270

# Usable text width inside a card once its own internal
# padding is subtracted. Use this (not a hand-picked
# number) for wraplength on any label that can hold
# variable-length text (activity names, advisor messages).
CARD_TEXT_WIDTH = CARD_WIDTH - 24

# Row 1: Clock / Next. Row 2: Mission / Daily Goals (the
# densest cards - title, pill, countdown, progress, buttons).
# Row 3: Focus Timer / Accountability / Advisor. Wide row:
# Cancelled Activities, full width along the bottom - tall
# enough to show several entries before its internal scroll
# is needed at all.
ROW1_HEIGHT = 134

ROW2_HEIGHT = 206

ROW3_HEIGHT = 149

WIDE_ROW_HEIGHT = 108

# =====================================================
# REFRESH
# =====================================================

CLOCK_REFRESH = 1000

UI_REFRESH = 1000