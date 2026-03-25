from __future__ import annotations

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.models.analysis import EmailSummary
from outlook_agent.models.email import EmailMessage
from outlook_agent.prompts import summarize as prompts
from outlook_agent.services.html_cleaner import clean_body


class Summarizer:
    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def summarize(self, email: EmailMessage) -> EmailSummary:
        body = clean_body(email.body_text, email.body_html)
        user_prompt = prompts.build_user_prompt(
            subject=email.subject,
            sender=email.sender,
            date=str(email.received_date),
            body=body,
        )
        data = self.llm.complete_json(prompts.SYSTEM_PROMPT, user_prompt)
        return EmailSummary(**data)
