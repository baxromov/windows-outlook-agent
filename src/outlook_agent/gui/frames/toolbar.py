"""Flat command bar — Outlook-style toolbar with text buttons."""

from __future__ import annotations

from typing import TYPE_CHECKING

import customtkinter as ctk

from outlook_agent.gui import theme as t

if TYPE_CHECKING:
    from outlook_agent.gui.app import OutlookAgentApp


class ToolbarFrame(ctk.CTkFrame):
    def __init__(self, parent: OutlookAgentApp, **kwargs) -> None:
        super().__init__(
            parent,
            fg_color=t.SURFACE,
            corner_radius=0,
            height=44,
            **kwargs,
        )
        self.app = parent

        # Refresh
        self.refresh_btn = ctk.CTkButton(
            self,
            text="Refresh",
            width=80,
            height=32,
            corner_radius=t.CORNER_SMALL,
            fg_color=t.PRIMARY,
            hover_color=t.PRIMARY_HOVER,
            text_color=t.ON_PRIMARY,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            command=self.app.on_refresh,
        )
        self.refresh_btn.pack(side="left", padx=(12, 6), pady=6)

        # Categorize All — subtle
        self.categorize_all_btn = ctk.CTkButton(
            self,
            text="Categorize All",
            width=100,
            height=32,
            corner_radius=t.CORNER_SMALL,
            fg_color=t.SECONDARY_CONTAINER,
            hover_color=t.SURFACE_HOVER,
            text_color=t.TEXT_PRIMARY,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            command=self.app.on_categorize_all,
        )
        self.categorize_all_btn.pack(side="left", padx=4, pady=6)

        # Settings — ghost button
        self.settings_btn = ctk.CTkButton(
            self,
            text="Settings",
            width=72,
            height=32,
            corner_radius=t.CORNER_SMALL,
            fg_color="transparent",
            hover_color=t.SURFACE_HOVER,
            text_color=t.TEXT_SECONDARY,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            command=self.app.on_open_settings,
        )
        self.settings_btn.pack(side="left", padx=4, pady=6)

        # Auto-process switch (right side)
        auto_frame = ctk.CTkFrame(self, fg_color="transparent")
        auto_frame.pack(side="right", padx=12, pady=6)

        self.auto_label = ctk.CTkLabel(
            auto_frame,
            text="Auto",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
        )
        self.auto_label.pack(side="left", padx=(0, 6))

        self.auto_var = ctk.BooleanVar(value=False)
        self.auto_switch = ctk.CTkSwitch(
            auto_frame,
            text="",
            variable=self.auto_var,
            command=self.app.on_auto_toggle,
            width=40,
            progress_color=t.PRIMARY,
            button_color="#FFFFFF",
            button_hover_color=t.PRIMARY_CONTAINER,
            fg_color=t.OUTLINE_VARIANT,
        )
        self.auto_switch.pack(side="left")

    def set_loading(self, loading: bool) -> None:
        state = "disabled" if loading else "normal"
        self.refresh_btn.configure(state=state)
        self.categorize_all_btn.configure(state=state)
        if loading:
            self.refresh_btn.configure(text="Loading...")
        else:
            self.refresh_btn.configure(text="Refresh")
