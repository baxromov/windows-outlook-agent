from pydantic import BaseModel


class EmailCategory(BaseModel):
    category: str
    confidence: float
    reasoning: str


class EmailSummary(BaseModel):
    summary: str
    key_points: list[str]
    sender_intent: str


class ActionItem(BaseModel):
    description: str
    assignee: str | None = None
    due_date: str | None = None
    priority: str  # high, medium, low
    source_snippet: str


class DraftResponse(BaseModel):
    subject: str
    body: str
    tone: str
