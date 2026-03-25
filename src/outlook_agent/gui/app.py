"""Outlook AI Agent — Flat minimalistic design."""

from __future__ import annotations

import threading

import customtkinter as ctk

from outlook_agent.gui import theme as t
from outlook_agent.gui.frames.detail_panel import DetailPanel
from outlook_agent.gui.frames.email_list import EmailListFrame
from outlook_agent.gui.frames.status_bar import StatusBar
from outlook_agent.gui.frames.toolbar import ToolbarFrame
from outlook_agent.gui.workers import BackgroundWorker
from outlook_agent.models.email import EmailMessage
from outlook_agent.pipeline.processor import EmailResult

try:
    import pystray
    from PIL import Image, ImageDraw

    _HAS_TRAY = True
except ImportError:
    _HAS_TRAY = False


def _create_tray_icon_image() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([4, 4, 60, 60], radius=8, fill=t.PRIMARY)
    draw.text((16, 16), "OA", fill="#FFFFFF")
    return img


class OutlookAgentApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("Outlook AI Agent")
        self.geometry("1050x680")
        self.minsize(850, 550)
        self.configure(fg_color=t.BG)

        # ── auto-process settings ───────────────────────────────
        self.auto_settings: dict = {
            "categorize": True,
            "summarize": True,
            "action-items": True,
            "draft-response": False,
            "interval_minutes": 5,
        }

        # ── background worker ────────────────────────────────────
        self.worker = BackgroundWorker(self)
        self.worker.start()

        # ── layout ───────────────────────────────────────────────
        self._build_ui()

        # ── system tray ──────────────────────────────────────────
        self._tray_icon = None
        if _HAS_TRAY:
            self._setup_tray()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # ── state ────────────────────────────────────────────────
        self._loaded_emails: list[EmailMessage] = []
        self._auto_timer_id = None

        # ── initial load ─────────────────────────────────────────
        self.status_bar.set_status("Connecting to Outlook...")
        self.after(500, self._initial_load)

    def _build_ui(self) -> None:
        # Toolbar
        self.toolbar = ToolbarFrame(self)
        self.toolbar.pack(fill="x")

        # Divider below toolbar
        ctk.CTkFrame(self, height=1, fg_color=t.DIVIDER).pack(fill="x")

        # Main content — two-pane with pack (avoids grid weight issues)
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)

        # Left pane — email list (fixed width)
        left = ctk.CTkFrame(content, fg_color=t.SURFACE, corner_radius=0, width=360)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)  # keep fixed width

        ctk.CTkLabel(
            left,
            text="Inbox",
            font=ctk.CTkFont(*t.TITLE_LARGE),
            text_color=t.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=12, pady=(8, 0))

        self.email_list = EmailListFrame(
            left,
            on_select=self._on_email_select,
            fg_color="transparent",
            corner_radius=0,
        )
        self.email_list.pack(fill="both", expand=True, pady=(2, 0))

        # Vertical divider (1px)
        ctk.CTkFrame(content, width=1, fg_color=t.DIVIDER, corner_radius=0).pack(
            side="left", fill="y"
        )

        # Right pane — detail (expands)
        right = ctk.CTkFrame(content, fg_color=t.SURFACE, corner_radius=0)
        right.pack(side="left", fill="both", expand=True)

        self.detail_panel = DetailPanel(
            right, app=self, fg_color="transparent", corner_radius=0,
        )
        self.detail_panel.pack(fill="both", expand=True)

        # Status bar
        self.status_bar = StatusBar(self)
        self.status_bar.pack(fill="x")

    # ── tray ─────────────────────────────────────────────────────

    def _setup_tray(self) -> None:
        menu = pystray.Menu(
            pystray.MenuItem("Show", self._tray_show),
            pystray.MenuItem("Quit", self._tray_quit),
        )
        self._tray_icon = pystray.Icon(
            "outlook-agent", _create_tray_icon_image(),
            "Outlook AI Agent", menu,
        )
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _tray_show(self, icon=None, item=None) -> None:
        self.after(0, self._restore_window)

    def _restore_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _tray_quit(self, icon=None, item=None) -> None:
        if self._tray_icon:
            self._tray_icon.stop()
        self.after(0, self.destroy)

    def _on_close(self) -> None:
        if _HAS_TRAY and self._tray_icon:
            self.withdraw()
        else:
            self.destroy()

    # ── event handlers ───────────────────────────────────────────

    def _initial_load(self) -> None:
        self.on_refresh()

    def on_refresh(self) -> None:
        self.toolbar.set_loading(True)
        self.status_bar.set_status("Loading emails...")
        self.worker.fetch_emails(
            on_success=self._on_emails_loaded,
            on_error=self._on_fetch_error,
        )

    def _on_emails_loaded(self, emails: list[EmailMessage]) -> None:
        self._loaded_emails = emails
        self.email_list.load_emails(emails)
        self.status_bar.set_count(len(emails))
        self.toolbar.set_loading(False)

        entry_ids = [e.entry_id for e in emails]
        self.worker.get_saved_categories(
            entry_ids,
            on_success=self._on_saved_categories_loaded,
            on_error=lambda exc: self.status_bar.set_status("Ready"),
        )

    def _on_saved_categories_loaded(self, saved: dict[str, dict]) -> None:
        for entry_id, info in saved.items():
            self.email_list.set_category_by_entry_id(entry_id, info["category"])

        total = len(self._loaded_emails)
        uncategorized = total - len(saved)

        if uncategorized > 0:
            self.status_bar.set_status(
                f"Categorizing {uncategorized} new email(s)..."
            )
            self.toolbar.set_loading(True)
            self.worker.categorize_uncategorized(
                self._loaded_emails,
                on_progress=self._on_categorize_progress,
                on_done=self._on_categorize_uncategorized_done,
                on_error=self._on_categorize_uncategorized_error,
            )
        else:
            self.status_bar.set_status(f"Ready \u2014 {len(saved)} categorized")

    def _on_categorize_progress(self, entry_id: str, category: str) -> None:
        self.email_list.set_category_by_entry_id(entry_id, category)

    def _on_categorize_uncategorized_done(self, results: dict[str, str]) -> None:
        self.toolbar.set_loading(False)
        self.status_bar.set_status(
            f"Ready \u2014 categorized {len(results)} new email(s)"
        )

    def _on_categorize_uncategorized_error(self, exc: Exception) -> None:
        self.toolbar.set_loading(False)
        self.status_bar.set_status(f"Categorize error: {exc}")

    def _on_fetch_error(self, exc: Exception) -> None:
        self.status_bar.set_status(f"Error: {exc}")
        self.toolbar.set_loading(False)

    def _on_email_select(self, email: EmailMessage) -> None:
        self.detail_panel.show_email(email)

    def on_categorize_all(self) -> None:
        if not self._loaded_emails:
            self.status_bar.set_status("No emails loaded — refresh first")
            return
        self.toolbar.set_loading(True)
        self.status_bar.set_status("Categorizing all emails...")
        self.worker.process_all(
            on_success=self._on_batch_done,
            on_error=self._on_batch_error,
            features=["categorize"],
            emails=self._loaded_emails,
        )

    def _on_batch_done(self, results: list[EmailResult]) -> None:
        self.toolbar.set_loading(False)
        count = 0
        for r in results:
            if r.category:
                count += 1
                self.email_list.set_category_by_entry_id(
                    r.email.entry_id, r.category.category
                )
        self.status_bar.set_status(f"Categorized {count} email(s)")

    def _on_batch_error(self, exc: Exception) -> None:
        self.toolbar.set_loading(False)
        self.status_bar.set_status(f"Error: {exc}")

    def on_open_settings(self) -> None:
        from outlook_agent.gui.frames.settings_dialog import SettingsDialog
        SettingsDialog(self)

    # ── auto-process ─────────────────────────────────────────────

    def on_auto_toggle(self) -> None:
        if self.toolbar.auto_var.get():
            self._start_auto_process()
            interval = self.auto_settings["interval_minutes"]
            self.status_bar.set_status(
                f"Auto-process enabled (every {interval} min)"
            )
        else:
            self._stop_auto_process()
            self.status_bar.set_status("Auto-process disabled")

    def _start_auto_process(self) -> None:
        self._auto_tick()

    def _get_enabled_features(self) -> list[str]:
        features = []
        for key in ("categorize", "summarize", "action-items", "draft-response"):
            if self.auto_settings.get(key, False):
                features.append(key)
        return features

    def _auto_tick(self) -> None:
        if not self.toolbar.auto_var.get():
            return

        features = self._get_enabled_features()
        if not features:
            self.status_bar.set_status("Auto: no features enabled (check Settings)")
        elif not self._loaded_emails:
            self.status_bar.set_status("Auto: no emails loaded, refreshing...")
            self.worker.fetch_emails(
                on_success=self._on_auto_emails_loaded,
                on_error=lambda e: self.status_bar.set_status(f"Auto error: {e}"),
            )
        else:
            self._run_auto_features(features)

        interval_ms = self.auto_settings["interval_minutes"] * 60_000
        self._auto_timer_id = self.after(interval_ms, self._auto_tick)

    def _on_auto_emails_loaded(self, emails: list[EmailMessage]) -> None:
        self._loaded_emails = emails
        self.email_list.load_emails(emails)
        self.status_bar.set_count(len(emails))
        features = self._get_enabled_features()
        if features:
            self._run_auto_features(features)

    def _run_auto_features(self, features: list[str]) -> None:
        self.status_bar.set_status(
            f"Auto: running {', '.join(features)}..."
        )
        self.worker.process_all(
            on_success=self._on_auto_done,
            on_error=lambda e: self.status_bar.set_status(f"Auto error: {e}"),
            features=features,
            emails=self._loaded_emails,
        )

    def _on_auto_done(self, results: list[EmailResult]) -> None:
        for r in results:
            if r.category:
                self.email_list.set_category_by_entry_id(
                    r.email.entry_id, r.category.category
                )
        self.status_bar.set_status(
            f"Auto: processed {len(results)} email(s)"
        )

    def _stop_auto_process(self) -> None:
        if self._auto_timer_id:
            self.after_cancel(self._auto_timer_id)
            self._auto_timer_id = None
