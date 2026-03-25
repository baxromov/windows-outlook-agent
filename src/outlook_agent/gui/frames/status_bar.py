"""Flat status bar — Outlook-style bottom info strip."""

from __future__ import annotations

import customtkinter as ctk

from outlook_agent.gui import theme as t


class StatusBar(ctk.CTkFrame):
    def __init__(self, parent, **kwargs) -> None:
        super().__init__(
            parent,
            height=28,
            fg_color=t.SURFACE,
            corner_radius=0,
            **kwargs,
        )

        # Top divider
        ctk.CTkFrame(self, height=1, fg_color=t.DIVIDER).pack(
            fill="x", side="top"
        )

        self.status_label = ctk.CTkLabel(
            self,
            text="Starting...",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
            anchor="w",
        )
        self.status_label.pack(side="left", padx=12, pady=2)

        self.count_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
            anchor="e",
        )
        self.count_label.pack(side="right", padx=12, pady=2)

    def set_status(self, text: str) -> None:
        self.status_label.configure(text=text)
        is_error = "error" in text.lower()
        color = t.ERROR if is_error else t.TEXT_SECONDARY
        self.status_label.configure(text_color=color)

    def set_count(self, count: int) -> None:
        self.count_label.configure(text=f"{count} emails")
