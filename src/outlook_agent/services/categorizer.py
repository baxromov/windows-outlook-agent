from __future__ import annotations

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.models.analysis import EmailCategory
from outlook_agent.models.email import EmailMessage
from outlook_agent.prompts import categorize as prompts
from outlook_agent.services.html_cleaner import clean_body


class Categorizer:
    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def categorize(self, email: EmailMessage) -> EmailCategory:
        body = clean_body(email.body_text, email.body_html)
        user_prompt = prompts.build_user_prompt(
            subject=email.subject,
            sender=email.sender,
            date=str(email.received_date),
            body=body,
        )
        data = self.llm.complete_json(prompts.SYSTEM_PROMPT, user_prompt)
        return EmailCategory(**data)
