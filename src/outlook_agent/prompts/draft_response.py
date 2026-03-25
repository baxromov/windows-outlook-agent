SYSTEM_PROMPT_TEMPLATE = """\
You are an email response drafting assistant. Draft a professional reply to the email.

Tone: {tone}

Respond with JSON only:
{{
  "subject": "Re: <original subject>",
  "body": "the full reply text",
  "tone": "{tone}"
}}\
"""


def get_system_prompt(tone: str = "formal") -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(tone=tone)


def build_user_prompt(subject: str, sender: str, date: str, body: str) -> str:
    return f"Subject: {subject}\nFrom: {sender}\nDate: {date}\n\nBody:\n{body}"
