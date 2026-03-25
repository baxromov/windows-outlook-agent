"""Background worker thread for COM and LLM operations.

All Outlook COM and Ollama calls run on a single dedicated thread to:
- Keep COM apartment model happy (CoInitialize once, use on same thread)
- Prevent GUI from freezing during slow LLM inference
- Serialize requests (local Ollama handles one at a time anyway)

Results are posted back to the GUI thread via root.after().
"""

from __future__ import annotations

import queue
import threading
from typing import Any, Callable

import pythoncom

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.adapters.outlook_com import OutlookClient
from outlook_agent.models.email import EmailMessage
from outlook_agent.pipeline.processor import EmailProcessor, EmailResult
from outlook_agent.services.category_store import CategoryStore


class BackgroundWorker(threading.Thread):
    """Single long-lived thread that owns COM and LLM resources."""

    def __init__(self, root) -> None:
        super().__init__(daemon=True)
        self.root = root
        self._queue: queue.Queue[tuple[Callable, Callable, Callable | None]] = (
            queue.Queue()
        )
        self.processor: EmailProcessor | None = None
        self.outlook: OutlookClient | None = None
        self.category_store: CategoryStore = CategoryStore()
        self.ready = threading.Event()

    def run(self) -> None:
        pythoncom.CoInitialize()
        try:
            self.outlook = OutlookClient(init_com=False)
            llm = OllamaClient()
            self.processor = EmailProcessor(outlook=self.outlook, llm=llm)
            self.ready.set()

            while True:
                task_fn, on_success, on_error = self._queue.get()
                try:
                    result = task_fn(self)
                    self.root.after(0, lambda r=result: on_success(r))
                except Exception as exc:
                    if on_error:
                        self.root.after(0, lambda e=exc: on_error(e))
        finally:
            pythoncom.CoUninitialize()

    def submit(
        self,
        task_fn: Callable[[BackgroundWorker], Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        self._queue.put((task_fn, on_success, on_error))

    # ── convenience methods (called from GUI) ────────────────────────

    def fetch_emails(
        self,
        on_success: Callable[[list[EmailMessage]], None],
        on_error: Callable[[Exception], None] | None = None,
        folder: str = "Inbox",
        limit: int = 25,
    ) -> None:
        def _task(w: BackgroundWorker) -> list[EmailMessage]:
            return w.outlook.get_messages(folder, limit)

        self.submit(_task, on_success, on_error)

    def categorize_email(
        self,
        email: EmailMessage,
        on_success: Callable[[EmailResult], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        def _task(w: BackgroundWorker) -> EmailResult:
            result = w.processor.process_single(email, ["categorize"])
            if result.category:
                w.category_store.save_category(
                    entry_id=email.entry_id,
                    category=result.category.category,
                    confidence=result.category.confidence,
                    reasoning=result.category.reasoning,
                    subject=email.subject,
                    sender=email.sender,
                )
            return result

        self.submit(_task, on_success, on_error)

    def categorize_uncategorized(
        self,
        emails: list[EmailMessage],
        on_progress: Callable[[str, str], None],
        on_done: Callable[[dict[str, str]], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Categorize only emails that don't have a saved category.

        on_progress(entry_id, category) — called after each email is categorized.
        on_done({entry_id: category}) — called when all done.
        """

        def _task(w: BackgroundWorker) -> dict[str, str]:
            entry_ids = [e.entry_id for e in emails]
            uncategorized_ids = w.category_store.get_uncategorized(entry_ids)
            if not uncategorized_ids:
                return {}

            uncategorized_ids_set = set(uncategorized_ids)
            to_process = [e for e in emails if e.entry_id in uncategorized_ids_set]

            results: dict[str, str] = {}
            for email in to_process:
                try:
                    result = w.processor.process_single(email, ["categorize"])
                    if result.category:
                        cat = result.category.category
                        w.category_store.save_category(
                            entry_id=email.entry_id,
                            category=cat,
                            confidence=result.category.confidence,
                            reasoning=result.category.reasoning,
                            subject=email.subject,
                            sender=email.sender,
                        )
                        results[email.entry_id] = cat
                        w.root.after(
                            0,
                            lambda eid=email.entry_id, c=cat: on_progress(eid, c),
                        )
                except Exception:
                    continue  # skip failed, continue with next
            return results

        self.submit(_task, on_done, on_error)

    def summarize_email(
        self,
        email: EmailMessage,
        on_success: Callable[[EmailResult], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        def _task(w: BackgroundWorker) -> EmailResult:
            return w.processor.process_single(email, ["summarize"])

        self.submit(_task, on_success, on_error)

    def extract_actions(
        self,
        email: EmailMessage,
        on_success: Callable[[EmailResult], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        def _task(w: BackgroundWorker) -> EmailResult:
            return w.processor.process_single(email, ["action-items"])

        self.submit(_task, on_success, on_error)

    def draft_reply(
        self,
        email: EmailMessage,
        on_success: Callable[[EmailResult], None],
        on_error: Callable[[Exception], None] | None = None,
        apply: bool = False,
        tone: str = "formal",
    ) -> None:
        def _task(w: BackgroundWorker) -> EmailResult:
            return w.processor.process_single(
                email, ["draft-response"], apply=apply, tone=tone
            )

        self.submit(_task, on_success, on_error)

    def process_all(
        self,
        on_success: Callable[[list[EmailResult]], None],
        on_error: Callable[[Exception], None] | None = None,
        features: list[str] | None = None,
        emails: list[EmailMessage] | None = None,
        folder: str = "Inbox",
        limit: int = 10,
    ) -> None:
        def _task(w: BackgroundWorker) -> list[EmailResult]:
            email_list = emails if emails is not None else w.outlook.get_messages(folder, limit)
            results = w.processor.process_emails(email_list, features)
            for r in results:
                if r.category:
                    try:
                        w.category_store.save_category(
                            entry_id=r.email.entry_id,
                            category=r.category.category,
                            confidence=r.category.confidence,
                            reasoning=r.category.reasoning,
                            subject=r.email.subject,
                            sender=r.email.sender,
                        )
                    except Exception:
                        pass
            return results

        self.submit(_task, on_success, on_error)

    def get_saved_categories(
        self,
        entry_ids: list[str],
        on_success: Callable[[dict[str, dict]], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Fetch saved categories from DB for given entry_ids."""

        def _task(w: BackgroundWorker) -> dict[str, dict]:
            return w.category_store.get_categories_bulk(entry_ids)

        self.submit(_task, on_success, on_error)
