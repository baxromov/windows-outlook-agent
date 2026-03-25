from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from outlook_agent.adapters.ollama_llm import OllamaClient
from outlook_agent.adapters.outlook_com import OutlookClient
from outlook_agent.pipeline.processor import EmailProcessor

app = typer.Typer(name="outlook-agent", help="AI-powered Outlook email agent")
console = Console()


def _get_processor() -> EmailProcessor:
    return EmailProcessor(outlook=OutlookClient(), llm=OllamaClient())


def _get_outlook() -> OutlookClient:
    return OutlookClient()


# ── folders ──────────────────────────────────────────────────────────


@app.command()
def folders():
    """List all Outlook mail folders."""
    outlook = _get_outlook()
    folder_list = outlook.get_folders()
    table = Table(title="Outlook Folders")
    table.add_column("Folder", style="cyan")
    for f in folder_list:
        table.add_row(f)
    console.print(table)


# ── inbox ────────────────────────────────────────────────────────────


@app.command()
def inbox(
    limit: int = typer.Option(10, help="Number of emails to show"),
    folder: str = typer.Option("Inbox", help="Folder to read from"),
):
    """List recent emails from a folder."""
    outlook = _get_outlook()
    emails = outlook.get_messages(folder, limit)
    table = Table(title=f"Recent Emails — {folder}")
    table.add_column("#", style="dim", width=4)
    table.add_column("From", style="green", max_width=30)
    table.add_column("Subject", style="white", max_width=50)
    table.add_column("Date", style="cyan", width=19)
    table.add_column("Entry ID", style="dim", max_width=20)
    for i, email in enumerate(emails, 1):
        table.add_row(
            str(i),
            email.sender[:30],
            email.subject[:50],
            email.received_date.strftime("%Y-%m-%d %H:%M"),
            email.entry_id[:20] + "...",
        )
    console.print(table)
    console.print(
        f"\n[dim]Use the Entry ID with other commands. "
        f"Full IDs can be long — copy from Outlook or use --limit.[/dim]"
    )


# ── categorize ───────────────────────────────────────────────────────


@app.command()
def categorize(
    limit: int = typer.Option(5, help="Number of emails to categorize"),
    folder: str = typer.Option("Inbox", help="Folder to read from"),
    apply: bool = typer.Option(False, help="Apply categories in Outlook"),
):
    """Categorize recent emails using AI."""
    proc = _get_processor()
    with console.status("[bold green]Categorizing emails..."):
        results = proc.process(folder, limit, ["categorize"], apply)

    table = Table(title="Email Categories")
    table.add_column("Subject", style="white", max_width=40)
    table.add_column("Category", style="yellow")
    table.add_column("Confidence", style="cyan", width=10)
    table.add_column("Reasoning", style="dim", max_width=40)
    for r in results:
        if r.category:
            table.add_row(
                r.email.subject[:40],
                r.category.category,
                f"{r.category.confidence:.0%}",
                r.category.reasoning[:40],
            )
    console.print(table)
    if apply:
        console.print("[green]Categories applied in Outlook.[/green]")


# ── summarize ────────────────────────────────────────────────────────


@app.command()
def summarize(
    entry_id: Optional[str] = typer.Argument(None, help="Email Entry ID"),
    limit: int = typer.Option(1, help="Number of emails (if no entry_id)"),
    folder: str = typer.Option("Inbox", help="Folder to read from"),
):
    """Summarize an email or recent emails."""
    proc = _get_processor()

    if entry_id:
        email = proc.outlook.get_message_by_id(entry_id)
        with console.status("[bold green]Summarizing..."):
            result = proc.process_single(email, ["summarize"])
        if result.summary:
            console.print(
                Panel(
                    f"[bold]{result.summary.summary}[/bold]\n\n"
                    f"[cyan]Key Points:[/cyan]\n"
                    + "\n".join(f"  - {p}" for p in result.summary.key_points)
                    + f"\n\n[yellow]Sender Intent:[/yellow] {result.summary.sender_intent}",
                    title=f"Summary: {email.subject[:50]}",
                )
            )
    else:
        with console.status("[bold green]Summarizing emails..."):
            results = proc.process(folder, limit, ["summarize"])
        for r in results:
            if r.summary:
                console.print(
                    Panel(
                        f"[bold]{r.summary.summary}[/bold]\n\n"
                        f"[cyan]Key Points:[/cyan]\n"
                        + "\n".join(
                            f"  - {p}" for p in r.summary.key_points
                        )
                        + f"\n\n[yellow]Sender Intent:[/yellow] {r.summary.sender_intent}",
                        title=f"Summary: {r.email.subject[:50]}",
                    )
                )


# ── actions ──────────────────────────────────────────────────────────


@app.command()
def actions(
    limit: int = typer.Option(5, help="Number of emails to scan"),
    folder: str = typer.Option("Inbox", help="Folder to read from"),
    apply: bool = typer.Option(False, help="Flag emails in Outlook"),
):
    """Extract action items from recent emails."""
    proc = _get_processor()
    with console.status("[bold green]Extracting action items..."):
        results = proc.process(folder, limit, ["action-items"], apply)

    table = Table(title="Action Items")
    table.add_column("Email", style="white", max_width=30)
    table.add_column("Action", style="green", max_width=40)
    table.add_column("Assignee", style="cyan", width=15)
    table.add_column("Due", style="yellow", width=12)
    table.add_column("Priority", style="red", width=8)

    for r in results:
        for item in r.action_items:
            table.add_row(
                r.email.subject[:30],
                item.description[:40],
                item.assignee or "-",
                item.due_date or "-",
                item.priority,
            )

    console.print(table)
    if apply:
        console.print("[green]Emails flagged for follow-up in Outlook.[/green]")


# ── draft ────────────────────────────────────────────────────────────


@app.command()
def draft(
    entry_id: Optional[str] = typer.Argument(None, help="Email Entry ID"),
    tone: str = typer.Option("formal", help="Tone: formal, casual, urgent"),
    folder: str = typer.Option("Inbox", help="Folder (if no entry_id)"),
    apply: bool = typer.Option(
        False, help="Save draft reply in Outlook"
    ),
):
    """Draft an AI response to an email."""
    proc = _get_processor()

    if entry_id:
        email = proc.outlook.get_message_by_id(entry_id)
    else:
        emails = proc.outlook.get_messages(folder, 1)
        if not emails:
            console.print("[red]No emails found.[/red]")
            raise typer.Exit(1)
        email = emails[0]

    with console.status("[bold green]Drafting response..."):
        result = proc.process_single(
            email, ["draft-response"], apply=apply, tone=tone
        )

    if result.draft:
        console.print(
            Panel(
                f"[bold]Subject:[/bold] {result.draft.subject}\n"
                f"[bold]Tone:[/bold] {result.draft.tone}\n\n"
                f"{result.draft.body}",
                title="Draft Response",
            )
        )
        if apply:
            console.print(
                "[green]Draft saved to Outlook Drafts folder.[/green]"
            )


# ── process (all features) ──────────────────────────────────────────


@app.command()
def process(
    limit: int = typer.Option(5, help="Number of emails to process"),
    folder: str = typer.Option("Inbox", help="Folder to read from"),
    features: str = typer.Option(
        "categorize,summarize,action-items",
        help="Comma-separated features: categorize,summarize,action-items,draft-response",
    ),
    apply: bool = typer.Option(False, help="Apply results to Outlook"),
    tone: str = typer.Option("formal", help="Tone for draft responses"),
):
    """Run multiple AI features on recent emails."""
    feature_list = [f.strip() for f in features.split(",")]
    proc = _get_processor()

    with console.status("[bold green]Processing emails..."):
        results = proc.process(folder, limit, feature_list, apply, tone)

    for r in results:
        console.print(f"\n[bold white]{'=' * 60}[/bold white]")
        console.print(
            f"[bold]Subject:[/bold] {r.email.subject}\n"
            f"[dim]From: {r.email.sender} | "
            f"{r.email.received_date.strftime('%Y-%m-%d %H:%M')}[/dim]"
        )

        if r.category:
            console.print(
                f"[yellow]Category:[/yellow] {r.category.category} "
                f"({r.category.confidence:.0%}) — {r.category.reasoning}"
            )

        if r.summary:
            console.print(f"[cyan]Summary:[/cyan] {r.summary.summary}")
            for p in r.summary.key_points:
                console.print(f"  - {p}")

        if r.action_items:
            console.print("[green]Action Items:[/green]")
            for item in r.action_items:
                due = f" (due {item.due_date})" if item.due_date else ""
                console.print(
                    f"  [{item.priority}] {item.description}{due}"
                )

        if r.draft:
            console.print(
                Panel(r.draft.body, title="Draft Response", border_style="blue")
            )

    console.print(
        f"\n[bold green]Processed {len(results)} email(s).[/bold green]"
    )


if __name__ == "__main__":
    app()
