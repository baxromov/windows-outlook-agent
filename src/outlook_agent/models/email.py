from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class EmailMessage:
    entry_id: str
    subject: str
    sender: str
    recipients: list[str]
    body_text: str
    body_html: str
    received_date: datetime
    conversation_id: str | None = None
    has_attachments: bool = False
    cc: list[str] = field(default_factory=list)
    folder: str = "Inbox"
