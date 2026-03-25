"""Email list with single-select category filter and compact rounded cards."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from outlook_agent.gui import theme as t
from outlook_agent.models.email import EmailMessage

_CAT_COLORS = {
    "urgent-action": "#D13438",
    "action-required": "#CA5010",
    "informational": "#107C10",
    "meeting": "#0078D4",
    "approval": "#8764B8",
    "external": "#486860",
    "internal-comms": "#605E5C",
    "low-priority": "#A19F9D",
}

_ALL_CATEGORIES = list(_CAT_COLORS.keys())

_SHORT_LABELS = {
    "urgent-action": "Urgent",
    "action-required": "Action",
    "informational": "Info",
    "meeting": "Meeting",
    "approval": "Approval",
    "external": "External",
    "internal-comms": "Internal",
    "low-priority": "Low",
}


class EmailListFrame(ctk.CTkFrame):
    """Email list with single-select filter and rounded card items."""

    def __init__(
        self,
        parent,
        on_select: Callable[[EmailMessage], None],
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self.on_select = on_select

        # ── filter chips (single select) ─────────────────────────
        self._filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._filter_frame.pack(fill="x", padx=6, pady=(4, 2))

        self._active_filter: str | None = None  # single select
        self._chip_buttons: dict[str, ctk.CTkButton] = {}
        self._build_filter_chips()

        ctk.CTkFrame(self, height=1, fg_color=t.DIVIDER_STRONG).pack(fill="x")

        # ── scrollable list ──────────────────────────────────────
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
        )
        self._scroll.pack(fill="both", expand=True)

        # ── state ────────────────────────────────────────────────
        self._cards: list[ctk.CTkFrame] = []
        self._card_data: list[dict] = []
        self._emails: list[EmailMessage] = []
        self._categories: dict[str, str] = {}
        self._selected_idx: int | None = None

    # ── filter chips (single select) ─────────────────────────────

    def _build_filter_chips(self) -> None:
        all_btn = ctk.CTkButton(
            self._filter_frame, text="All", width=0, height=22,
            corner_radius=t.CORNER_SMALL,
            fg_color=t.PRIMARY, hover_color=t.PRIMARY_HOVER,
            text_color=t.ON_PRIMARY, font=ctk.CTkFont(*t.LABEL_SMALL),
            command=self._on_filter_all,
        )
        all_btn.grid(row=0, column=0, padx=(0, 2), pady=1)
        self._chip_buttons["all"] = all_btn

        for idx, cat in enumerate(_ALL_CATEGORIES):
            col = (idx + 1) % 5
            row = (idx + 1) // 5
            btn = ctk.CTkButton(
                self._filter_frame, text=_SHORT_LABELS[cat], width=0, height=22,
                corner_radius=t.CORNER_SMALL,
                fg_color="transparent", hover_color=t.SURFACE_HOVER,
                text_color=t.TEXT_SECONDARY, font=ctk.CTkFont(*t.LABEL_SMALL),
                command=lambda c=cat: self._on_filter_select(c),
            )
            btn.grid(row=row, column=col, padx=1, pady=1, sticky="ew")
            self._chip_buttons[cat] = btn

        for c in range(5):
            self._filter_frame.columnconfigure(c, weight=1)

    def _on_filter_all(self) -> None:
        self._active_filter = None
        self._update_chip_styles()
        self._apply_filter()

    def _on_filter_select(self, category: str) -> None:
        # Single select: tap again to deselect
        if self._active_filter == category:
            self._active_filter = None
        else:
            self._active_filter = category
        self._update_chip_styles()
        self._apply_filter()

    def _update_chip_styles(self) -> None:
        all_btn = self._chip_buttons["all"]
        if self._active_filter is None:
            all_btn.configure(fg_color=t.PRIMARY, text_color=t.ON_PRIMARY)
        else:
            all_btn.configure(fg_color="transparent", text_color=t.TEXT_SECONDARY)

        for cat, btn in self._chip_buttons.items():
            if cat == "all":
                continue
            if cat == self._active_filter:
                btn.configure(fg_color=_CAT_COLORS[cat], text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=t.TEXT_SECONDARY)

    def _apply_filter(self) -> None:
        self._selected_idx = None
        for card in self._cards:
            card.pack_forget()
        for i, card in enumerate(self._cards):
            cat = self._categories.get(self._emails[i].entry_id)
            if self._active_filter is None or cat == self._active_filter:
                card.pack(fill="x", padx=6, pady=2)

    # ── public API ───────────────────────────────────────────────

    def load_emails(self, emails: list[EmailMessage]) -> None:
        for card in self._cards:
            card.destroy()
        self._cards.clear()
        self._card_data.clear()
        self._emails = emails
        self._categories.clear()
        self._selected_idx = None
        self._active_filter = None
        self._update_chip_styles()

        for i, email in enumerate(emails):
            card, data = self._create_card(i, email)
            card.pack(fill="x", padx=6, pady=2)
            self._cards.append(card)
            self._card_data.append(data)

    def set_category(self, index: int, category: str) -> None:
        if index < 0 or index >= len(self._card_data):
            return
        self._categories[self._emails[index].entry_id] = category

        data = self._card_data[index]
        color = _CAT_COLORS.get(category, t.TEXT_SECONDARY)

        # Show badge
        badge = data["badge"]
        badge.configure(
            text=f" {_SHORT_LABELS.get(category, category)} ",
            fg_color=color, text_color="#FFFFFF",
        )
        badge.pack(side="left", pady=(0, 1))

        if self._active_filter is not None and category != self._active_filter:
            self._cards[index].pack_forget()

    def set_category_by_entry_id(self, entry_id: str, category: str) -> None:
        for i, email in enumerate(self._emails):
            if email.entry_id == entry_id:
                self.set_category(i, category)
                return

    # ── card creation ────────────────────────────────────────────

    def _create_card(
        self, index: int, email: EmailMessage,
    ) -> tuple[ctk.CTkFrame, dict]:
        card = ctk.CTkFrame(
            self._scroll, fg_color=t.SURFACE_ALT,
            corner_radius=8, cursor="hand2",
        )

        # Subject — compact, no extra height
        subj = email.subject[:58] or "(No Subject)"
        subject_lbl = ctk.CTkLabel(
            card, text=subj,
            font=ctk.CTkFont(*t.TITLE_SMALL), text_color=t.TEXT_PRIMARY,
            anchor="w",
        )
        subject_lbl.pack(fill="x", padx=8, pady=(5, 0))

        # From · datetime
        sender = email.sender
        if "@" in sender:
            sender = sender.split("@")[0]
        date_str = email.received_date.strftime("%b %d, %H:%M")

        meta_lbl = ctk.CTkLabel(
            card,
            text=f"{sender[:25]}  \u00b7  {date_str}",
            font=ctk.CTkFont(*t.BODY_SMALL), text_color=t.TEXT_SECONDARY,
            anchor="w",
        )
        meta_lbl.pack(fill="x", padx=8, pady=0)

        # Badge row (hidden until set_category)
        badge_row = ctk.CTkFrame(card, fg_color="transparent")
        badge_row.pack(fill="x", padx=8, pady=(0, 4))

        badge = ctk.CTkLabel(
            badge_row, text="", height=18,
            font=ctk.CTkFont(*t.LABEL_SMALL),
            text_color="#FFFFFF", fg_color="transparent",
            corner_radius=t.CORNER_SMALL, anchor="w",
        )
        # Not packed yet — shown by set_category()

        # Click binding
        for widget in [card, subject_lbl, meta_lbl, badge_row]:
            widget.bind("<Button-1>", lambda e, idx=index: self._on_click(idx))

        return card, {"badge": badge, "card": card}

    def _on_click(self, index: int) -> None:
        if self._selected_idx is not None and self._selected_idx < len(self._card_data):
            self._card_data[self._selected_idx]["card"].configure(fg_color=t.SURFACE_ALT)
        self._selected_idx = index
        self._card_data[index]["card"].configure(fg_color=t.SURFACE_SELECTED)
        self.on_select(self._emails[index])
