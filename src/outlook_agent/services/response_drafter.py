from __future__ import annotations

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.models.analysis import DraftResponse
from outlook_agent.models.email import EmailMessage
from outlook_agent.prompts import draft_response as prompts
from outlook_agent.services.html_cleaner import clean_body


class ResponseDrafter:
    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def draft(
        self, email: EmailMessage, tone: str = "formal"
    ) -> DraftResponse:
        body = clean_body(email.body_text, email.body_html)
        system_prompt = prompts.get_system_prompt(tone)
        user_prompt = prompts.build_user_prompt(
            subject=email.subject,
            sender=email.sender,
            date=str(email.received_date),
            body=body,
        )
        data = self.llm.complete_json(system_prompt, user_prompt)
        return DraftResponse(**data)
