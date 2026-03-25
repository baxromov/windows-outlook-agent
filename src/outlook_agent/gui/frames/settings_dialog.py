"""Settings dialog — flat Outlook style."""

from __future__ import annotations

from typing import TYPE_CHECKING

import customtkinter as ctk

from outlook_agent.gui import theme as t

if TYPE_CHECKING:
    from outlook_agent.gui.app import OutlookAgentApp


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent: OutlookAgentApp) -> None:
        super().__init__(parent)
        self.app = parent

        self.title("Settings")
        self.geometry("420x560")
        self.minsize(420, 400)
        self.configure(fg_color=t.SURFACE)

        self.transient(parent)
        self.grab_set()

        # ── Scrollable content so nothing gets clipped ──────────
        content = ctk.CTkScrollableFrame(
            self, fg_color=t.SURFACE, corner_radius=0,
        )
        content.pack(fill="both", expand=True)

        # Header
        ctk.CTkLabel(
            content,
            text="Auto-Process Settings",
            font=ctk.CTkFont(*t.TITLE_LARGE),
            text_color=t.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=20, pady=(16, 2))

        ctk.CTkLabel(
            content,
            text="Choose which AI features run during auto-process.",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkFrame(content, height=1, fg_color=t.DIVIDER).pack(
            fill="x", padx=20, pady=(0, 8)
        )

        # Toggle vars
        self.categorize_var = ctk.BooleanVar(
            value=self.app.auto_settings["categorize"]
        )
        self.summarize_var = ctk.BooleanVar(
            value=self.app.auto_settings["summarize"]
        )
        self.actions_var = ctk.BooleanVar(
            value=self.app.auto_settings["action-items"]
        )
        self.draft_var = ctk.BooleanVar(
            value=self.app.auto_settings["draft-response"]
        )

        toggles = [
            ("Categorize", "Classify emails into categories", self.categorize_var, t.CATEGORY_COLOR),
            ("Summarize", "Generate summaries with key points", self.summarize_var, t.SUMMARY_COLOR),
            ("Extract Actions", "Identify tasks and deadlines", self.actions_var, t.ACTION_ITEMS_COLOR),
            ("Draft Reply", "Auto-generate response drafts", self.draft_var, t.DRAFT_COLOR),
        ]

        for title, desc, var, color in toggles:
            self._create_toggle(content, title, desc, var, color)

        # Interval
        ctk.CTkFrame(content, height=1, fg_color=t.DIVIDER).pack(
            fill="x", padx=20, pady=(12, 10)
        )

        interval_frame = ctk.CTkFrame(content, fg_color="transparent")
        interval_frame.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(
            interval_frame,
            text="Interval",
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            text_color=t.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        self.interval_var = ctk.StringVar(
            value=str(self.app.auto_settings["interval_minutes"])
        )
        ctk.CTkOptionMenu(
            interval_frame,
            values=["1", "2", "5", "10", "15", "30"],
            variable=self.interval_var,
            width=70,
            height=30,
            corner_radius=t.CORNER_SMALL,
            fg_color=t.SECONDARY_CONTAINER,
            button_color=t.SURFACE_CONTAINER_HIGH,
            text_color=t.TEXT_PRIMARY,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
        ).pack(side="right")

        ctk.CTkLabel(
            interval_frame,
            text="min",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
        ).pack(side="right", padx=(0, 6))

        # Save
        ctk.CTkButton(
            content,
            text="Save",
            width=120,
            height=32,
            corner_radius=t.CORNER_SMALL,
            fg_color=t.PRIMARY,
            hover_color=t.PRIMARY_HOVER,
            text_color=t.ON_PRIMARY,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            command=self._on_save,
        ).pack(pady=(16, 20))

    def _create_toggle(
        self, parent, title: str, desc: str, var: ctk.BooleanVar, color: str,
    ) -> None:
        row = ctk.CTkFrame(parent, fg_color=t.SURFACE_ALT, corner_radius=0)
        row.pack(fill="x", padx=20, pady=2)

        # Color bar
        ctk.CTkFrame(row, width=3, fg_color=color, corner_radius=0).pack(
            side="left", fill="y"
        )

        text_frame = ctk.CTkFrame(row, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True, padx=10, pady=6)

        ctk.CTkLabel(
            text_frame, text=title,
            font=ctk.CTkFont(*t.TITLE_SMALL), text_color=t.TEXT_PRIMARY, anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            text_frame, text=desc,
            font=ctk.CTkFont(*t.BODY_SMALL), text_color=t.TEXT_SECONDARY, anchor="w",
        ).pack(fill="x")

        ctk.CTkSwitch(
            row, text="", variable=var, width=40,
            progress_color=t.PRIMARY, button_color="#FFFFFF",
            button_hover_color=t.PRIMARY_CONTAINER, fg_color=t.OUTLINE_VARIANT,
        ).pack(side="right", padx=10, pady=6)

    def _on_save(self) -> None:
        self.app.auto_settings = {
            "categorize": self.categorize_var.get(),
            "summarize": self.summarize_var.get(),
            "action-items": self.actions_var.get(),
            "draft-response": self.draft_var.get(),
            "interval_minutes": int(self.interval_var.get()),
        }
        if self.app.toolbar.auto_var.get():
            self.app._stop_auto_process()
            self.app._start_auto_process()
        self.destroy()
