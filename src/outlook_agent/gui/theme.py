"""Outlook-inspired flat light theme — clean, minimal, professional."""

# ── Colors (Outlook / Fluent light) ──────────────────────────────────

PRIMARY = "#0078D4"           # Outlook blue
PRIMARY_HOVER = "#106EBE"
ON_PRIMARY = "#FFFFFF"
PRIMARY_CONTAINER = "#DEECF9"
ON_PRIMARY_CONTAINER = "#004578"

SECONDARY = "#605E5C"
ON_SECONDARY = "#FFFFFF"
SECONDARY_CONTAINER = "#F3F2F1"
ON_SECONDARY_CONTAINER = "#323130"

ERROR = "#D13438"
ON_ERROR = "#FFFFFF"
ERROR_CONTAINER = "#FDE7E9"

# Surfaces — Outlook uses white + very subtle grays
BG = "#F5F5F5"               # window background
SURFACE = "#FFFFFF"           # card / panel background
SURFACE_ALT = "#FAF9F8"      # alternate row / secondary surface
SURFACE_HOVER = "#F3F2F1"    # hover state
SURFACE_SELECTED = "#EBF3FC" # selected item (light blue tint)

# keep old names as aliases so existing code doesn't break
ON_SURFACE = "#242424"
SURFACE_CONTAINER_LOWEST = SURFACE
SURFACE_CONTAINER_LOW = SURFACE_ALT
SURFACE_CONTAINER = "#F3F2F1"
SURFACE_CONTAINER_HIGH = "#EDEBE9"
SURFACE_CONTAINER_HIGHEST = "#E1DFDD"

TEXT_PRIMARY = "#242424"
TEXT_SECONDARY = "#605E5C"
TEXT_DISABLED = "#A19F9D"

DIVIDER = "#EDEBE9"          # subtle horizontal lines
DIVIDER_STRONG = "#D2D0CE"

OUTLINE = "#605E5C"
OUTLINE_VARIANT = "#D2D0CE"

INVERSE_SURFACE = "#292929"
INVERSE_ON_SURFACE = "#F5F5F5"

# ── Feature accent colors ───────────────────────────────────────────

CATEGORY_COLOR = "#0078D4"
SUMMARY_COLOR = "#107C10"     # green
ACTION_ITEMS_COLOR = "#CA5010" # orange
DRAFT_COLOR = "#8764B8"       # purple

# ── Typography (Segoe UI — native Windows / Outlook) ────────────────

FONT_FAMILY = "Segoe UI"

DISPLAY_LARGE = (FONT_FAMILY, 32)
DISPLAY_MEDIUM = (FONT_FAMILY, 26)

HEADLINE_LARGE = (FONT_FAMILY, 22)
HEADLINE_MEDIUM = (FONT_FAMILY, 18)
HEADLINE_SMALL = (FONT_FAMILY, 16)

TITLE_LARGE = (FONT_FAMILY, 15, "bold")
TITLE_MEDIUM = (FONT_FAMILY, 13, "bold")
TITLE_SMALL = (FONT_FAMILY, 12, "bold")

BODY_LARGE = (FONT_FAMILY, 14)
BODY_MEDIUM = (FONT_FAMILY, 13)
BODY_SMALL = (FONT_FAMILY, 12)

LABEL_LARGE = (FONT_FAMILY, 13, "bold")
LABEL_MEDIUM = (FONT_FAMILY, 12, "bold")
LABEL_SMALL = (FONT_FAMILY, 11)

# ── Corners — flat / barely rounded ─────────────────────────────────

CORNER_NONE = 0
CORNER_SMALL = 4
CORNER_MEDIUM = 4
CORNER_LARGE = 4
CORNER_EXTRA_LARGE = 4
CORNER_FULL = 4              # was pill, now barely rounded
