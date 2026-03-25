from __future__ import annotations

from outlook_agent.config import settings

try:
    from bs4 import BeautifulSoup

    def _html_to_text(html: str) -> str:
        soup = BeautifulSoup(html, "lxml")
        return soup.get_text(separator="\n", strip=True)

except ImportError:

    def _html_to_text(html: str) -> str:
        return html


def clean_body(body_text: str, body_html: str) -> str:
    """Return clean plain text from an email, truncated to max length."""
    text = body_text.strip()
    if not text and body_html:
        text = _html_to_text(body_html)
    return text[: settings.max_body_length]
