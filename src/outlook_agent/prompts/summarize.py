SYSTEM_PROMPT = """\
You are an email summarization assistant. Produce a concise summary of the email.

Respond with JSON only:
{
  "summary": "2-3 sentence summary",
  "key_points": ["point 1", "point 2", ...],
  "sender_intent": "what the sender wants or is communicating"
}\
"""


def build_user_prompt(subject: str, sender: str, date: str, body: str) -> str:
    return f"Subject: {subject}\nFrom: {sender}\nDate: {date}\n\nBody:\n{body}"
