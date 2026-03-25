"""Flat detail panel — Outlook-style email view with AI result sections."""

from __future__ import annotations

from typing import TYPE_CHECKING

import customtkinter as ctk

from outlook_agent.gui import theme as t
from outlook_agent.models.email import EmailMessage
from outlook_agent.pipeline.processor import EmailResult
from outlook_agent.services.html_cleaner import clean_body

if TYPE_CHECKING:
    from outlook_agent.gui.app import OutlookAgentApp


class DetailPanel(ctk.CTkScrollableFrame):
    """Right pane: email detail, AI result sections, and action buttons."""

    def __init__(self, parent, app: OutlookAgentApp, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self.app = app
        self._email: EmailMessage | None = None
        self._result_widgets: list[ctk.CTkFrame] = []

        # ── empty state ──────────────────────────────────────────
        self.empty_label = ctk.CTkLabel(
            self,
            text="Select an email to view",
            font=ctk.CTkFont(*t.BODY_LARGE),
            text_color=t.TEXT_DISABLED,
        )
        self.empty_label.pack(expand=True, pady=120)

        # ── header ───────────────────────────────────────────────
        self.header = ctk.CTkFrame(self, fg_color="transparent")

        self.subject_label = ctk.CTkLabel(
            self.header,
            text="",
            font=ctk.CTkFont(*t.HEADLINE_SMALL),
            text_color=t.TEXT_PRIMARY,
            anchor="w",
            wraplength=540,
        )
        self.subject_label.pack(fill="x", padx=16, pady=(12, 4))

        self.meta_label = ctk.CTkLabel(
            self.header,
            text="",
            font=ctk.CTkFont(*t.BODY_SMALL),
            text_color=t.TEXT_SECONDARY,
            anchor="w",
            justify="left",
            wraplength=540,
        )
        self.meta_label.pack(fill="x", padx=16, pady=(0, 8))

        # divider
        ctk.CTkFrame(self.header, height=1, fg_color=t.DIVIDER).pack(
            fill="x", padx=16
        )

        # ── email body ───────────────────────────────────────────
        self.body_frame = ctk.CTkFrame(self, fg_color="transparent")

        self.body_textbox = ctk.CTkTextbox(
            self.body_frame,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            text_color=t.TEXT_PRIMARY,
            fg_color=t.SURFACE,
            corner_radius=0,
            wrap="word",
            height=200,
            activate_scrollbars=True,
        )
        self.body_textbox.pack(fill="both", expand=True, padx=12, pady=4)

        # ── action buttons ───────────────────────────────────────
        self.buttons_frame = ctk.CTkFrame(self, fg_color="transparent")

        btn_configs = [
            ("Categorize", t.CATEGORY_COLOR, self._on_categorize),
            ("Summarize", t.SUMMARY_COLOR, self._on_summarize),
            ("Actions", t.ACTION_ITEMS_COLOR, self._on_extract_actions),
            ("Draft Reply", t.DRAFT_COLOR, self._on_draft_reply),
        ]
        for col, (text, color, cmd) in enumerate(btn_configs):
            btn = ctk.CTkButton(
                self.buttons_frame,
                text=text,
                width=110,
                height=32,
                corner_radius=t.CORNER_SMALL,
                fg_color=color,
                hover_color=self._darken(color),
                text_color="#FFFFFF",
                font=ctk.CTkFont(*t.BODY_MEDIUM),
                command=cmd,
            )
            btn.grid(row=0, column=col, padx=4, pady=6)
            setattr(self, f"_btn_{col}", btn)

        self._all_buttons = [getattr(self, f"_btn_{i}") for i in range(4)]

        # ── results area ─────────────────────────────────────────
        self.results_frame = ctk.CTkFrame(self, fg_color="transparent")

    # ── public ───────────────────────────────────────────────────

    def show_email(self, email: EmailMessage) -> None:
        self._email = email
        self._clear_results()

        self.empty_label.pack_forget()
        self.header.pack(fill="x")
        self.body_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.buttons_frame.pack(fill="x", padx=12, pady=(4, 0))
        self.results_frame.pack(fill="x", padx=4, pady=(4, 12))

        self.subject_label.configure(text=email.subject or "(No Subject)")

        sender = email.sender
        if "@" in sender and len(sender) > 40:
            sender = sender[:40] + "..."
        meta = [
            f"From:  {sender}",
            f"To:  {', '.join(email.recipients[:3])}",
            f"Date:  {email.received_date.strftime('%A, %B %d, %Y at %H:%M')}",
        ]
        if email.has_attachments:
            meta.append("Attachments:  Yes")
        self.meta_label.configure(text="\n".join(meta))

        body_text = clean_body(email.body_text, email.body_html)
        self.body_textbox.configure(state="normal")
        self.body_textbox.delete("0.0", "end")
        self.body_textbox.insert("0.0", body_text or "(No body)")
        self.body_textbox.configure(state="disabled")

        self._set_buttons_enabled(True)

    def show_result(self, result: EmailResult) -> None:
        if result.category:
            pct = f"{result.category.confidence:.0%}"
            self._add_section(
                title="Category",
                accent=t.CATEGORY_COLOR,
                content=f"{result.category.category}  ({pct})\n{result.category.reasoning}",
            )
        if result.summary:
            points = "\n".join(f"  \u2022  {p}" for p in result.summary.key_points)
            self._add_section(
                title="Summary",
                accent=t.SUMMARY_COLOR,
                content=f"{result.summary.summary}\n\n{points}\n\nIntent: {result.summary.sender_intent}",
            )
        if result.action_items:
            lines = "\n".join(
                f"  {'[!]' if item.priority == 'high' else '[-]' if item.priority == 'medium' else '[ ]'}  "
                f"{item.description}"
                + (f"  (due {item.due_date})" if item.due_date else "")
                for item in result.action_items
            )
            self._add_section(
                title=f"Action Items ({len(result.action_items)})",
                accent=t.ACTION_ITEMS_COLOR,
                content=lines,
            )
        if result.draft:
            self._add_section(
                title=f"Draft Reply  \u2014  {result.draft.tone}",
                accent=t.DRAFT_COLOR,
                content=f"Subject: {result.draft.subject}\n\n{result.draft.body}",
            )

    def show_loading(self, feature: str) -> None:
        self._add_section(
            title=feature,
            accent=t.TEXT_DISABLED,
            content="Analyzing with AI...",
        )
        self._set_buttons_enabled(False)

    def show_error(self, message: str) -> None:
        self._add_section(
            title="Error",
            accent=t.ERROR,
            content=message,
        )

    # ── result section (flat, with left accent bar) ──────────────

    def _add_section(self, title: str, accent: str, content: str) -> None:
        section = ctk.CTkFrame(
            self.results_frame, fg_color=t.SURFACE_ALT, corner_radius=0,
        )
        section.pack(fill="x", padx=8, pady=3)

        # Left accent bar
        ctk.CTkFrame(
            section, width=3, fg_color=accent, corner_radius=0,
        ).pack(side="left", fill="y")

        inner = ctk.CTkFrame(section, fg_color="transparent")
        inner.pack(side="left", fill="both", expand=True, padx=12, pady=8)

        ctk.CTkLabel(
            inner,
            text=title,
            font=ctk.CTkFont(*t.TITLE_SMALL),
            text_color=accent,
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            inner,
            text=content,
            font=ctk.CTkFont(*t.BODY_MEDIUM),
            text_color=t.TEXT_PRIMARY,
            anchor="w",
            justify="left",
            wraplength=480,
        ).pack(fill="x", pady=(2, 0))

        self._result_widgets.append(section)

    def _clear_results(self) -> None:
        for w in self._result_widgets:
            w.destroy()
        self._result_widgets.clear()

    def _set_buttons_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in self._all_buttons:
            btn.configure(state=state)

    @staticmethod
    def _darken(hex_color: str) -> str:
        r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
        f = 0.85
        return f"#{int(r*f):02x}{int(g*f):02x}{int(b*f):02x}"

    # ── button handlers ──────────────────────────────────────────

    def _on_categorize(self) -> None:
        if not self._email:
            return
        self._clear_results()
        self.show_loading("Categorizing")
        self.app.worker.categorize_email(
            self._email, self._on_result, self._on_ai_error
        )

    def _on_summarize(self) -> None:
        if not self._email:
            return
        self._clear_results()
        self.show_loading("Summarizing")
        self.app.worker.summarize_email(
            self._email, self._on_result, self._on_ai_error
        )

    def _on_extract_actions(self) -> None:
        if not self._email:
            return
        self._clear_results()
        self.show_loading("Extracting Actions")
        self.app.worker.extract_actions(
            self._email, self._on_result, self._on_ai_error
        )

    def _on_draft_reply(self) -> None:
        if not self._email:
            return
        self._clear_results()
        self.show_loading("Drafting Reply")
        self.app.worker.draft_reply(
            self._email, self._on_result, self._on_ai_error, apply=True,
        )

    def _on_result(self, result: EmailResult) -> None:
        self._clear_results()
        self._set_buttons_enabled(True)
        self.show_result(result)

    def _on_ai_error(self, exc: Exception) -> None:
        self._clear_results()
        self._set_buttons_enabled(True)
        self.show_error(str(exc))
