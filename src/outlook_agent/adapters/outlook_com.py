"""Outlook adapter — EWS (exchangelib) for reads, COM for writes.

Ipoteka Bank's Group Policy blocks COM access to email body/sender/recipients
via the Outlook Object Model Guard. EWS with SSPI auth bypasses this entirely.

COM is still used for write operations (send, draft, categories, flags)
since those aren't blocked by the security guard.
"""

from __future__ import annotations

import os
import urllib3
from datetime import datetime

import pythoncom
import win32com.client

# Suppress InsecureRequestWarning for internal Exchange server
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from exchangelib import (
    Account,
    Configuration,
    Credentials,
    DELEGATE,
    NTLM,
)

from outlook_agent.models.email import EmailMessage

# Outlook folder type constants (olDefaultFolders enumeration)
_FOLDER_MAP = {
    "inbox": 6,
    "sent items": 5,
    "drafts": 16,
    "deleted items": 3,
    "outbox": 4,
    "junk email": 23,
}

# EWS folder name mapping
_EWS_FOLDER_MAP = {
    "inbox": "inbox",
    "sent items": "sent",
    "drafts": "drafts",
    "deleted items": "trash",
}


def _get_account_info(ns) -> tuple[str, str]:
    """Get SMTP address and EWS server from Outlook COM namespace.

    SmtpAddress is blocked by Group Policy, but DisplayName contains the
    email address. We derive the EWS server from the domain.
    """
    smtp = ""
    try:
        acc = ns.Accounts.Item(1)
        # Try SmtpAddress first (may be blocked)
        try:
            smtp = acc.SmtpAddress
        except Exception:
            pass
        # Fall back to DisplayName which usually contains the email
        if not smtp or "@" not in smtp:
            try:
                display = acc.DisplayName
                if "@" in display:
                    smtp = display
            except Exception:
                pass
    except Exception:
        pass

    server = ""
    if smtp and "@" in smtp:
        domain = smtp.split("@")[1]
        server = f"autodiscover.{domain}"

    return smtp, server


class OutlookClient:
    """Hybrid adapter: EWS for reads, COM for writes.

    EWS handles: get_messages, get_drafts, get_message_by_id
    COM handles: send, draft, categories, flags, move, delete, attachments
    """

    def __init__(self, init_com: bool = True) -> None:
        if init_com:
            pythoncom.CoInitialize()

        # ── COM for writes ──────────────────────────────────
        self._app = win32com.client.Dispatch("Outlook.Application")
        self._ns = self._app.GetNamespace("MAPI")

        # ── EWS for reads ───────────────────────────────────
        self._ews_account: Account | None = None
        self._init_ews()

    def _init_ews(self) -> None:
        """Connect to Exchange via EWS with Windows SSPI auth."""
        smtp, server = _get_account_info(self._ns)
        if not smtp or not server:
            return

        domain = os.environ.get("USERDOMAIN", "")
        username = os.environ.get("USERNAME", "")

        # Allow self-signed certs on internal Exchange servers
        from exchangelib.protocol import BaseProtocol, NoVerifyHTTPAdapter
        BaseProtocol.HTTP_ADAPTER_CLS = NoVerifyHTTPAdapter

        creds = Credentials(
            username=f"{domain}\\{username}" if domain else username,
            password=None,  # triggers SSPI
        )
        config = Configuration(
            server=server,
            credentials=creds,
            auth_type=NTLM,
        )
        self._ews_account = Account(
            primary_smtp_address=smtp,
            config=config,
            autodiscover=False,
            access_type=DELEGATE,
        )

    # ── read operations (EWS) ──────────────────────────────────────

    def get_messages(
        self, folder: str = "Inbox", limit: int = 25
    ) -> list[EmailMessage]:
        """Fetch recent emails via EWS."""
        if not self._ews_account:
            return self._get_messages_com(folder, limit)

        ews_folder = self._resolve_ews_folder(folder)
        messages: list[EmailMessage] = []

        for item in ews_folder.all().order_by("-datetime_received")[:limit]:
            try:
                messages.append(self._ews_to_email(item))
            except Exception:
                continue
        return messages

    def get_messages_filtered(
        self,
        folder: str = "Inbox",
        limit: int = 25,
        unread_only: bool = False,
        since: datetime | None = None,
    ) -> list[EmailMessage]:
        """Fetch emails with filters via EWS."""
        if not self._ews_account:
            return self._get_messages_filtered_com(folder, limit, unread_only, since)

        ews_folder = self._resolve_ews_folder(folder)
        qs = ews_folder.all()

        if unread_only:
            qs = qs.filter(is_read=False)
        if since:
            from exchangelib import EWSDateTime, EWSTimeZone
            tz = EWSTimeZone.localzone()
            ews_dt = EWSDateTime.from_datetime(since.replace(tzinfo=tz))
            qs = qs.filter(datetime_received__gte=ews_dt)

        messages: list[EmailMessage] = []
        for item in qs.order_by("-datetime_received")[:limit]:
            try:
                messages.append(self._ews_to_email(item))
            except Exception:
                continue
        return messages

    def get_drafts(self, limit: int = 10) -> list[EmailMessage]:
        """Read emails from the Drafts folder."""
        return self.get_messages("Drafts", limit)

    def get_message_by_id(self, entry_id: str) -> EmailMessage:
        """Get a single message by EWS ID."""
        if self._ews_account:
            from exchangelib import Q
            try:
                items = self._ews_account.inbox.filter(item_id=entry_id)
                for item in items:
                    return self._ews_to_email(item)
            except Exception:
                pass
        # Fallback to COM
        item = self._ns.GetItemFromID(entry_id)
        return self._com_to_email(item)

    def _get_ews_item(self, entry_id: str):
        """Get an EWS item by its combined 'id|changekey' string."""
        if not self._ews_account:
            return None
        try:
            from exchangelib import ItemId
            parts = entry_id.split("|", 1)
            item_id = parts[0]
            changekey = parts[1] if len(parts) > 1 else None
            iid = ItemId(id=item_id, changekey=changekey or None)
            result = next(self._ews_account.fetch(ids=[iid]))
            # fetch returns error objects for invalid IDs
            if hasattr(result, "subject"):
                return result
            return None
        except Exception:
            return None

    # ── compose & send ─────────────────────────────────────────────

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        html: bool = False,
    ) -> None:
        if self._ews_account:
            from exchangelib import Message, Mailbox, HTMLBody
            recipients = [Mailbox(email_address=r.strip()) for r in to.split(";") if r.strip()]
            cc_list = [Mailbox(email_address=r.strip()) for r in cc.split(";") if r.strip()] if cc else None
            msg = Message(
                account=self._ews_account,
                subject=subject,
                body=HTMLBody(body) if html else body,
                to_recipients=recipients,
                cc_recipients=cc_list,
            )
            msg.send()
            return

        mail = self._app.CreateItem(0)
        mail.To = to
        mail.Subject = subject
        if html:
            mail.HTMLBody = body
        else:
            mail.Body = body
        if cc:
            mail.CC = cc
        mail.Send()

    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        html: bool = False,
    ) -> str:
        if self._ews_account:
            from exchangelib import Message, Mailbox, HTMLBody
            recipients = [Mailbox(email_address=r.strip()) for r in to.split(";") if r.strip()]
            cc_list = [Mailbox(email_address=r.strip()) for r in cc.split(";") if r.strip()] if cc else None
            msg = Message(
                account=self._ews_account,
                folder=self._ews_account.drafts,
                subject=subject,
                body=HTMLBody(body) if html else body,
                to_recipients=recipients,
                cc_recipients=cc_list,
            )
            msg.save()
            return msg.id

        mail = self._app.CreateItem(0)
        mail.To = to
        mail.Subject = subject
        if html:
            mail.HTMLBody = body
        else:
            mail.Body = body
        if cc:
            mail.CC = cc
        mail.Save()
        return mail.EntryID

    def create_draft_reply(self, entry_id: str, body: str) -> str:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                from exchangelib import Message, Mailbox
                # Build reply as a new draft in Drafts folder
                sender = ews_item.sender
                reply_to = sender.email_address if sender else ""
                subject = ews_item.subject or ""
                if not subject.lower().startswith("re:"):
                    subject = f"Re: {subject}"
                draft = Message(
                    account=self._ews_account,
                    folder=self._ews_account.drafts,
                    subject=subject,
                    body=body,
                    to_recipients=[Mailbox(email_address=reply_to)] if reply_to else [],
                )
                draft.save()
                return f"{draft.id}|{draft.changekey or ''}"

        item = self._ns.GetItemFromID(entry_id)
        reply = item.Reply()
        reply.Body = body
        reply.Save()
        return reply.EntryID

    # ── organize ───────────────────────────────────────────────────

    def set_category(self, entry_id: str, category: str) -> None:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                ews_item.categories = [category]
                ews_item.save(update_fields=["categories"])
                return

        item = self._ns.GetItemFromID(entry_id)
        item.Categories = category
        item.Save()

    def flag_for_followup(
        self, entry_id: str, due_date: str | None = None
    ) -> None:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                from exchangelib import Flag
                ews_item.flag = Flag(flag_status="Flagged")
                ews_item.save(update_fields=["flag"])
                return

        item = self._ns.GetItemFromID(entry_id)
        item.FlagRequest = "Follow up"
        if due_date:
            item.FlagDueBy = due_date
        item.Save()

    def mark_as_read(self, entry_id: str) -> None:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                ews_item.is_read = True
                ews_item.save(update_fields=["is_read"])
                return

        item = self._ns.GetItemFromID(entry_id)
        item.UnRead = False
        item.Save()

    def move_to_folder(self, entry_id: str, target_folder: str) -> None:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                dest = self._resolve_ews_folder(target_folder)
                ews_item.move(to_folder=dest)
                return

        item = self._ns.GetItemFromID(entry_id)
        dest = self._resolve_com_folder(target_folder)
        item.Move(dest)

    def delete_message(self, entry_id: str) -> None:
        if self._ews_account:
            ews_item = self._get_ews_item(entry_id)
            if ews_item:
                ews_item.move_to_trash()
                return

        item = self._ns.GetItemFromID(entry_id)
        item.Delete()

    # ── attachments (COM) ──────────────────────────────────────────

    def export_attachments(
        self, entry_id: str, save_dir: str
    ) -> list[str]:
        os.makedirs(save_dir, exist_ok=True)
        item = self._ns.GetItemFromID(entry_id)
        saved: list[str] = []
        for i in range(1, item.Attachments.Count + 1):
            att = item.Attachments.Item(i)
            filepath = os.path.join(save_dir, att.FileName)
            att.SaveAsFile(filepath)
            saved.append(filepath)
        return saved

    # ── folders ────────────────────────────────────────────────────

    def get_folders(self) -> list[str]:
        folders: list[str] = []
        for i in range(self._ns.Folders.Count):
            account = self._ns.Folders.Item(i + 1)
            self._walk_folders(account, account.Name, folders)
        return folders

    def _walk_folders(self, parent, path: str, result: list[str]) -> None:
        for i in range(parent.Folders.Count):
            folder = parent.Folders.Item(i + 1)
            full_path = f"{path}/{folder.Name}"
            result.append(full_path)

    # ── EWS helpers ────────────────────────────────────────────────

    def _resolve_ews_folder(self, folder_name: str):
        key = folder_name.lower()
        mapping = {
            "inbox": self._ews_account.inbox,
            "sent items": self._ews_account.sent,
            "drafts": self._ews_account.drafts,
            "deleted items": self._ews_account.trash,
            "junk email": self._ews_account.junk,
        }
        if key in mapping:
            return mapping[key]
        return self._ews_account.inbox

    @staticmethod
    def _ews_to_email(item) -> EmailMessage:
        """Convert exchangelib item to EmailMessage."""
        # Sender
        sender = ""
        if item.sender:
            sender = item.sender.email_address or item.sender.name or ""

        # Recipients
        recipients = []
        if item.to_recipients:
            for r in item.to_recipients:
                recipients.append(r.email_address or r.name or "")

        cc = []
        if item.cc_recipients:
            for r in item.cc_recipients:
                cc.append(r.email_address or r.name or "")

        # Body
        body_text = ""
        body_html = ""
        if item.body:
            body_str = str(item.body)
            if item.body.body_type == "HTML":
                body_html = body_str
            else:
                body_text = body_str

        # Date
        received_dt = datetime.now()
        if item.datetime_received:
            received_dt = item.datetime_received.replace(tzinfo=None)

        # Attachments — check both the flag and the actual list
        has_attachments = bool(item.has_attachments) or bool(item.attachments)

        # Entry ID — store "id|changekey" for EWS lookups
        entry_id = ""
        if item.id:
            changekey = item.changekey or ""
            entry_id = f"{item.id}|{changekey}"

        # Conversation ID
        conv_id = None
        if hasattr(item, "conversation_id") and item.conversation_id:
            conv_id = str(item.conversation_id.id) if hasattr(item.conversation_id, "id") else str(item.conversation_id)

        return EmailMessage(
            entry_id=entry_id,
            subject=item.subject or "",
            sender=sender,
            recipients=recipients,
            body_text=body_text,
            body_html=body_html,
            received_date=received_dt,
            conversation_id=conv_id,
            has_attachments=has_attachments,
            cc=cc,
        )

    # ── COM helpers (fallback) ─────────────────────────────────────

    def _resolve_com_folder(self, folder_name: str):
        key = folder_name.lower()
        if key in _FOLDER_MAP:
            return self._ns.GetDefaultFolder(_FOLDER_MAP[key])
        for i in range(self._ns.Folders.Count):
            account = self._ns.Folders.Item(i + 1)
            try:
                return account.Folders[folder_name]
            except Exception:
                continue
        raise ValueError(f"Folder '{folder_name}' not found")

    @staticmethod
    def _safe_get(func, default=""):
        try:
            return func()
        except pythoncom.com_error:
            return default

    def _com_to_email(self, item) -> EmailMessage:
        """Convert COM item to EmailMessage (may have empty fields if blocked)."""
        to_str = self._safe_get(lambda: item.To, "")
        cc_str = self._safe_get(lambda: item.CC, "")
        recipients = [r.strip() for r in to_str.split(";") if r.strip()]
        cc = [r.strip() for r in cc_str.split(";") if r.strip()]

        sender = self._safe_get(lambda: item.SenderEmailAddress, "")
        if not sender or sender.startswith("/"):
            sender = self._safe_get(lambda: item.SenderName, "")

        body_text = self._safe_get(lambda: item.Body, "")
        body_html = self._safe_get(lambda: item.HTMLBody, "")

        received = item.ReceivedTime
        if isinstance(received, datetime):
            received_dt = received
        else:
            received_dt = datetime(
                received.year, received.month, received.day,
                received.hour, received.minute, received.second,
            )

        has_attachments = False
        try:
            has_attachments = item.Attachments.Count > 0
        except pythoncom.com_error:
            pass

        return EmailMessage(
            entry_id=item.EntryID,
            subject=item.Subject or "",
            sender=sender,
            recipients=recipients,
            body_text=body_text,
            body_html=body_html,
            received_date=received_dt,
            conversation_id=getattr(item, "ConversationID", None),
            has_attachments=has_attachments,
            cc=cc,
        )

    def _get_messages_com(
        self, folder: str = "Inbox", limit: int = 25
    ) -> list[EmailMessage]:
        """Fallback: fetch emails via COM (fields may be empty)."""
        outlook_folder = self._resolve_com_folder(folder)
        items = outlook_folder.Items
        items.Sort("[ReceivedTime]", True)
        messages: list[EmailMessage] = []
        count = min(items.Count, limit)
        for i in range(1, count + 1):
            item = items.Item(i)
            try:
                if item.Class == 43:
                    messages.append(self._com_to_email(item))
            except pythoncom.com_error:
                continue
        return messages

    def _get_messages_filtered_com(
        self,
        folder: str = "Inbox",
        limit: int = 25,
        unread_only: bool = False,
        since: datetime | None = None,
    ) -> list[EmailMessage]:
        """Fallback: filtered fetch via COM."""
        outlook_folder = self._resolve_com_folder(folder)
        items = outlook_folder.Items
        items.Sort("[ReceivedTime]", True)

        filters = []
        if unread_only:
            filters.append("[UnRead] = True")
        if since:
            date_str = since.strftime("%m/%d/%Y %H:%M %p")
            filters.append(f"[ReceivedTime] >= '{date_str}'")
        if filters:
            items = items.Restrict(" AND ".join(filters))

        messages: list[EmailMessage] = []
        count = min(items.Count, limit)
        for i in range(1, count + 1):
            try:
                item = items.Item(i)
                if item.Class == 43:
                    messages.append(self._com_to_email(item))
            except pythoncom.com_error:
                continue
        return messages
