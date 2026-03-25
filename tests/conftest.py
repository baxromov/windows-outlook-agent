from datetime import datetime

import pytest

from outlook_agent.models.email import EmailMessage


@pytest.fixture
def sample_email() -> EmailMessage:
    return EmailMessage(
        entry_id="ABC123",
        subject="Q4 Budget Review - Action Required",
        sender="john.smith@example.com",
        recipients=["team@example.com"],
        body_text=(
            "Hi Team,\n\n"
            "Please review the attached Q4 budget report and provide your "
            "feedback by Friday, March 7th.\n\n"
            "Key items to address:\n"
            "1. Marketing spend is 15% over budget\n"
            "2. IT infrastructure costs need reallocation\n"
            "3. New headcount requests for Q1\n\n"
            "Please schedule a meeting with your department heads to discuss.\n\n"
            "Best regards,\nJohn"
        ),
        body_html="",
        received_date=datetime(2026, 2, 24, 10, 30),
        conversation_id="CONV001",
        has_attachments=True,
    )
