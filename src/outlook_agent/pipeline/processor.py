from __future__ import annotations

from dataclasses import dataclass, field

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.adapters.outlook_com import OutlookClient
from outlook_agent.models.analysis import (
    ActionItem,
    DraftResponse,
    EmailCategory,
    EmailSummary,
)
from outlook_agent.models.email import EmailMessage
from outlook_agent.services.action_extractor import ActionExtractor
from outlook_agent.services.categorizer import Categorizer
from outlook_agent.services.response_drafter import ResponseDrafter
from outlook_agent.services.summarizer import Summarizer


@dataclass
class EmailResult:
    email: EmailMessage
    category: EmailCategory | None = None
    summary: EmailSummary | None = None
    action_items: list[ActionItem] = field(default_factory=list)
    draft: DraftResponse | None = None


class EmailProcessor:
    """Orchestrates: fetch emails -> AI analysis -> optional write-back."""

    def __init__(
        self,
        outlook: OutlookClient,
        llm: OllamaClient,
    ) -> None:
        self.outlook = outlook
        self.categorizer = Categorizer(llm)
        self.summarizer = Summarizer(llm)
        self.action_extractor = ActionExtractor(llm)
        self.response_drafter = ResponseDrafter(llm)

    def process(
        self,
        folder: str = "Inbox",
        limit: int = 10,
        features: list[str] | None = None,
        apply: bool = False,
        tone: str = "formal",
    ) -> list[EmailResult]:
        if features is None:
            features = ["categorize", "summarize", "action-items"]

        emails = self.outlook.get_messages(folder, limit)
        return self.process_emails(emails, features, apply, tone)

    def process_emails(
        self,
        emails: list[EmailMessage],
        features: list[str] | None = None,
        apply: bool = False,
        tone: str = "formal",
    ) -> list[EmailResult]:
        if features is None:
            features = ["categorize", "summarize", "action-items"]

        results: list[EmailResult] = []
        for email in emails:
            try:
                result = self.process_single(email, features, apply, tone)
                results.append(result)
            except Exception:
                continue
        return results

    def process_single(
        self,
        email: EmailMessage,
        features: list[str],
        apply: bool = False,
        tone: str = "formal",
    ) -> EmailResult:
        result = EmailResult(email=email)

        if "categorize" in features:
            try:
                result.category = self.categorizer.categorize(email)
                if apply and result.category:
                    self.outlook.set_category(
                        email.entry_id, result.category.category
                    )
            except Exception:
                pass

        if "summarize" in features:
            try:
                result.summary = self.summarizer.summarize(email)
            except Exception:
                pass

        if "action-items" in features:
            try:
                result.action_items = self.action_extractor.extract(email)
                if apply and result.action_items:
                    self.outlook.flag_for_followup(email.entry_id)
            except Exception:
                pass

        if "draft-response" in features:
            try:
                result.draft = self.response_drafter.draft(email, tone)
                if apply and result.draft:
                    self.outlook.create_draft_reply(
                        email.entry_id, result.draft.body
                    )
            except Exception:
                pass

        return result
