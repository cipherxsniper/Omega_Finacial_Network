#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════╗
║            MailBot — Personal Gmail Watcher          ║
║   Runs forever in your terminal. Watches, reads,     ║
║   replies, deletes, and organizes your Gmail.        ║
╚══════════════════════════════════════════════════════╝

SETUP (one-time):
  pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client rich openai

  Then follow the OAuth setup instructions printed on first run.
"""

import os
import sys
import time
import json
import base64
import textwrap
import threading
import re
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ── Dependency check ──────────────────────────────────────────────────────────
MISSING = []
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.prompt import Prompt, Confirm
    from rich.live import Live
    from rich.layout import Layout
    from rich.spinner import Spinner as RichSpinner
    from rich.columns import Columns
    from rich import box
    from rich.markup import escape
except ImportError:
    MISSING.append("rich")

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    MISSING.append("google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")

try:
    from openai import OpenAI  # used only if OPENAI_API_KEY set; optional
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

if MISSING:
    print("Missing dependencies. Install with:")
    print(f"  pip install {' '.join(MISSING)}")
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────
SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]
TOKEN_FILE   = os.path.expanduser("~/.mailbot_token.json")
CREDS_FILE   = os.path.expanduser("~/.mailbot_credentials.json")
SEEN_FILE    = os.path.expanduser("~/.mailbot_seen.json")
POLL_SECONDS = 30   # how often to check for new mail

console = Console()

# ── OAuth helpers ─────────────────────────────────────────────────────────────

def get_credentials():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDS_FILE):
                console.print(Panel(
                    "[bold yellow]First-time setup required![/]\n\n"
                    "1. Go to [link=https://console.cloud.google.com]console.cloud.google.com[/link]\n"
                    "2. Create a project → Enable [bold]Gmail API[/bold]\n"
                    "3. Create OAuth 2.0 credentials (Desktop app)\n"
                    "4. Download JSON → save as [bold cyan]~/.mailbot_credentials.json[/bold cyan]\n\n"
                    "Then re-run this script.",
                    title="[bold red]Setup Needed[/]",
                    border_style="red"
                ))
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return creds

# ── Gmail API wrappers ─────────────────────────────────────────────────────────

def get_service():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)

def list_messages(service, query="in:inbox", max_results=25):
    try:
        r = service.users().messages().list(
            userId="me", q=query, maxResults=max_results
        ).execute()
        return r.get("messages", [])
    except HttpError as e:
        console.print(f"[red]API error: {e}[/]")
        return []

def get_message(service, msg_id):
    try:
        return service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()
    except HttpError as e:
        console.print(f"[red]Failed to fetch message {msg_id}: {e}[/]")
        return None

def get_thread(service, thread_id):
    try:
        return service.users().threads().get(
            userId="me", id=thread_id, format="full"
        ).execute()
    except HttpError as e:
        console.print(f"[red]Failed to fetch thread: {e}[/]")
        return None

def parse_headers(msg):
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    return headers

def get_body(msg):
    """Extract plain text body from a Gmail message."""
    payload = msg.get("payload", {})
    body = ""

    def extract(part):
        nonlocal body
        mime = part.get("mimeType", "")
        data = part.get("body", {}).get("data", "")
        if mime == "text/plain" and data:
            body += base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
        for sub in part.get("parts", []):
            extract(sub)

    extract(payload)
    return body.strip() or msg.get("snippet", "")

def send_reply(service, original_msg, reply_text, to_addr=None):
    headers = parse_headers(original_msg)
    to      = to_addr or headers.get("from", "")
    subject = headers.get("subject", "")
    if not subject.lower().startswith("re:"):
        subject = "Re: " + subject
    thread_id = original_msg.get("threadId")
    msg_id    = headers.get("message-id", "")

    msg = MIMEText(reply_text)
    msg["To"]         = to
    msg["Subject"]    = subject
    msg["In-Reply-To"] = msg_id
    msg["References"]  = msg_id

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    try:
        service.users().messages().send(
            userId="me", body={"raw": raw, "threadId": thread_id}
        ).execute()
        return True
    except HttpError as e:
        console.print(f"[red]Send error: {e}[/]")
        return False

def send_new_email(service, to, subject, body):
    msg = MIMEText(body)
    msg["To"]      = to
    msg["Subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    try:
        service.users().messages().send(
            userId="me", body={"raw": raw}
        ).execute()
        return True
    except HttpError as e:
        console.print(f"[red]Send error: {e}[/]")
        return False

def trash_message(service, msg_id):
    try:
        service.users().messages().trash(userId="me", id=msg_id).execute()
        return True
    except HttpError as e:
        console.print(f"[red]Trash error: {e}[/]")
        return False

def mark_read(service, msg_id):
    try:
        service.users().messages().modify(
            userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD"]}
        ).execute()
    except HttpError:
        pass

def mark_unread(service, msg_id):
    try:
        service.users().messages().modify(
            userId="me", id=msg_id, body={"addLabelIds": ["UNREAD"]}
        ).execute()
    except HttpError:
        pass

def archive_message(service, msg_id):
    try:
        service.users().messages().modify(
            userId="me", id=msg_id, body={"removeLabelIds": ["INBOX"]}
        ).execute()
        return True
    except HttpError as e:
        console.print(f"[red]Archive error: {e}[/]")
        return False

def get_labels(service):
    try:
        r = service.users().labels().list(userId="me").execute()
        return r.get("labels", [])
    except HttpError:
        return []

def get_profile(service):
    try:
        return service.users().getProfile(userId="me").execute()
    except HttpError:
        return {}

# ── Seen-IDs persistence ──────────────────────────────────────────────────────

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()

def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)

# ── AI reply helper (optional, needs OPENAI_API_KEY) ─────────────────────────

def ai_draft_reply(subject, body_text, sender):
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or not HAS_OPENAI:
        return None
    try:
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful email assistant. Write concise, professional, friendly replies."},
                {"role": "user", "content": f"Draft a reply to this email.\nFrom: {sender}\nSubject: {subject}\n\n{body_text[:1500]}"}
            ],
            max_tokens=400
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return None

# ── Category detection ────────────────────────────────────────────────────────

def categorize(headers, snippet):
    frm  = headers.get("from", "").lower()
    subj = headers.get("subject", "").lower()
    text = frm + " " + subj + " " + snippet.lower()

    if re.search(r"urgent|asap|action required|immediately|critical", text):
        return "URGENT", "bold red"
    if re.search(r"unsubscribe|newsletter|digest|no-?reply|noreply|notification", text):
        return "NEWS", "yellow"
    if re.search(r"@(gmail|yahoo|hotmail|outlook|icloud|me\.com)", frm):
        return "PERSONAL", "magenta"
    if re.search(r"invoice|receipt|order|payment|ticket|booking", text):
        return "FINANCE", "cyan"
    return "WORK", "blue"

# ── Display helpers ───────────────────────────────────────────────────────────

def banner():
    console.print(Panel(
        "[bold cyan]MailBot[/bold cyan] [dim]—[/dim] [white]Personal Gmail Watcher[/white]\n"
        "[dim]Always watching. Type [bold]?[/bold] for commands.[/dim]",
        border_style="cyan",
        padding=(0, 2)
    ))

def fmt_from(frm):
    """Extract display name from From header."""
    m = re.match(r'^"?([^"<]+)"?\s*<', frm)
    return m.group(1).strip() if m else frm.split("@")[0]

def fmt_date(date_str):
    """Format date header to short human string."""
    try:
        for fmt in ["%a, %d %b %Y %H:%M:%S %z", "%d %b %Y %H:%M:%S %z"]:
            try:
                dt = datetime.strptime(date_str[:31].strip(), fmt)
                now = datetime.now(dt.tzinfo)
                delta = now - dt
                if delta.days == 0:
                    return dt.strftime("%I:%M %p")
                elif delta.days < 7:
                    return dt.strftime("%a %I:%M %p")
                return dt.strftime("%b %d")
            except Exception:
                continue
    except Exception:
        pass
    return date_str[:16] if date_str else ""

def print_inbox(messages_meta):
    """Print a rich inbox table."""
    table = Table(
        show_header=True, header_style="bold cyan",
        border_style="dim", box=box.SIMPLE_HEAVY,
        expand=True, padding=(0, 1)
    )
    table.add_column("#",        style="dim", width=4, justify="right")
    table.add_column("Cat",      width=8)
    table.add_column("From",     width=22, no_wrap=True)
    table.add_column("Subject",  ratio=1)
    table.add_column("Date",     width=11, justify="right", style="dim")
    table.add_column("ID",       width=18, style="dim", no_wrap=True)

    for i, m in enumerate(messages_meta, 1):
        unread    = "UNREAD" in m.get("labelIds", [])
        headers   = m["_headers"]
        cat, col  = categorize(headers, m.get("snippet", ""))
        frm       = fmt_from(headers.get("from", "?"))
        subj      = headers.get("subject", "(no subject)")
        date      = fmt_date(headers.get("date", ""))

        style = "bold" if unread else ""
        table.add_row(
            str(i),
            Text(cat, style=col),
            Text(frm, style=style),
            Text(subj, style=style),
            date,
            m["id"],
        )

    console.print(table)

def print_message(msg):
    """Print a full message in a panel."""
    headers = parse_headers(msg)
    body    = get_body(msg)
    cat, _  = categorize(headers, msg.get("snippet", ""))

    meta = (
        f"[bold cyan]From:[/]    {escape(headers.get('from','?'))}\n"
        f"[bold cyan]To:[/]      {escape(headers.get('to','?'))}\n"
        f"[bold cyan]Date:[/]    {headers.get('date','')}\n"
        f"[bold cyan]Subject:[/] [bold]{escape(headers.get('subject','(no subject)'))}[/bold]\n"
        f"[bold cyan]Category:[/] {cat}"
    )
    console.print(Panel(meta, border_style="cyan", padding=(0, 1)))

    wrapped = "\n".join(textwrap.fill(line, width=100) if len(line) > 100 else line
                        for line in body.split("\n"))
    console.print(Panel(
        escape(wrapped[:3000]) + ("[dim]…[/dim]" if len(body) > 3000 else ""),
        border_style="dim", padding=(1, 2)
    ))

def help_text():
    table = Table(show_header=False, box=box.SIMPLE, border_style="dim", padding=(0, 2))
    table.add_column("Cmd",  style="bold cyan", width=18)
    table.add_column("Desc", style="white")
    cmds = [
        ("inbox [query]",    "Show inbox (optional Gmail search query)"),
        ("read <#|id>",      "Read a message by list number or ID"),
        ("reply <#|id>",     "Reply to a message (opens editor)"),
        ("compose",          "Write a new email"),
        ("delete <#|id>",    "Move message to trash"),
        ("archive <#|id>",   "Archive (remove from inbox)"),
        ("markread <#|id>",  "Mark as read"),
        ("unread <#|id>",    "Mark as unread"),
        ("search <query>",   "Search Gmail (supports all Gmail operators)"),
        ("bulk delete <q>",  "Trash ALL emails matching a query"),
        ("bulk archive <q>", "Archive ALL emails matching a query"),
        ("labels",           "List your Gmail labels"),
        ("profile",          "Show account info"),
        ("watch",            "Toggle background watcher (on/off)"),
        ("interval <sec>",   "Set watcher poll interval (default 30s)"),
        ("clear",            "Clear the terminal"),
        ("quit / exit",      "Exit MailBot"),
        ("?  / help",        "Show this help"),
    ]
    for c, d in cmds:
        table.add_row(c, d)
    console.print(Panel(table, title="[bold cyan]Commands[/]", border_style="cyan"))

# ── Background watcher ────────────────────────────────────────────────────────

class Watcher(threading.Thread):
    def __init__(self, service, interval=POLL_SECONDS):
        super().__init__(daemon=True)
        self.service  = service
        self.interval = interval
        self.running  = True
        self.seen     = load_seen()
        self._lock    = threading.Lock()
        self.new_count = 0

    def run(self):
        while self.running:
            self._check()
            time.sleep(self.interval)

    def _check(self):
        msgs = list_messages(self.service, query="in:inbox is:unread", max_results=20)
        new_ones = []
        for m in msgs:
            if m["id"] not in self.seen:
                full = get_message(self.service, m["id"])
                if full:
                    new_ones.append(full)
                    with self._lock:
                        self.seen.add(m["id"])
        if new_ones:
            save_seen(self.seen)
            with self._lock:
                self.new_count += len(new_ones)
            # Print notifications
            console.print()
            for msg in new_ones:
                h = parse_headers(msg)
                cat, col = categorize(h, msg.get("snippet",""))
                console.print(
                    f"[bold green]▶ NEW MAIL[/] "
                    f"[{col}][{cat}][/{col}] "
                    f"[bold]{escape(fmt_from(h.get('from','?')))}[/bold] — "
                    f"{escape(h.get('subject','(no subject)'))}"
                )
            console.print("[dim]Type [bold]inbox[/bold] to view • Press Enter[/dim]")

    def stop(self):
        self.running = False

# ── Resolve message # or ID from last inbox list ──────────────────────────────

_last_list: list = []

def resolve(arg: str):
    """Return message dict from # (1-based) or raw ID."""
    global _last_list
    if arg.isdigit():
        idx = int(arg) - 1
        if 0 <= idx < len(_last_list):
            return _last_list[idx]
        console.print(f"[red]No message #{arg} in current list.[/]")
        return None
    # treat as raw ID
    for m in _last_list:
        if m["id"] == arg:
            return m
    console.print(f"[red]ID '{arg}' not in current list. Run [bold]inbox[/bold] first.[/]")
    return None

# ── Inline editor (multi-line input) ─────────────────────────────────────────

def multiline_input(prompt_text="Body (type END on a blank line to finish):"):
    console.print(f"[dim]{prompt_text}[/dim]")
    lines = []
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt):
            break
        if line.strip().upper() == "END":
            break
        lines.append(line)
    return "\n".join(lines)

# ── Main REPL ─────────────────────────────────────────────────────────────────

def main():
    global _last_list, POLL_SECONDS

    console.clear()
    banner()

    with console.status("[cyan]Connecting to Gmail…[/]"):
        try:
            service = get_service()
            profile = get_profile(service)
        except Exception as e:
            console.print(f"[red]Failed to connect: {e}[/]")
            sys.exit(1)

    email_addr = profile.get("emailAddress", "unknown")
    console.print(f"[green]✓ Connected as [bold]{email_addr}[/bold][/green]")
    console.print(f"[dim]Watcher polling every {POLL_SECONDS}s. Type [bold]?[/bold] for help.[/dim]\n")

    watcher = Watcher(service, interval=POLL_SECONDS)
    watcher.start()
    watching = True

    # Auto-load inbox on start
    with console.status("[cyan]Loading inbox…[/]"):
        msgs_stub = list_messages(service, query="in:inbox", max_results=25)
        full_metas = []
        for m in msgs_stub:
            full = get_message(service, m["id"])
            if full:
                full["_headers"] = parse_headers(full)
                full_metas.append(full)
        _last_list = full_metas

    print_inbox(_last_list)

    # ── REPL loop ──────────────────────────────────────────────────────────────
    while True:
        try:
            raw = Prompt.ask("\n[bold cyan]mailbot[/bold cyan][dim]>[/dim]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Bye![/dim]")
            watcher.stop()
            break

        if not raw:
            continue

        parts = raw.split(None, 1)
        cmd   = parts[0].lower()
        arg   = parts[1].strip() if len(parts) > 1 else ""

        # ── inbox ────────────────────────────────────────────────────────────
        if cmd == "inbox":
            query = arg or "in:inbox"
            with console.status("[cyan]Fetching…[/]"):
                stubs = list_messages(service, query=query, max_results=25)
                metas = []
                for m in stubs:
                    full = get_message(service, m["id"])
                    if full:
                        full["_headers"] = parse_headers(full)
                        metas.append(full)
                _last_list = metas
            print_inbox(_last_list)

        # ── search ───────────────────────────────────────────────────────────
        elif cmd == "search":
            if not arg:
                console.print("[yellow]Usage: search <query>[/]"); continue
            with console.status(f"[cyan]Searching '{arg}'…[/]"):
                stubs = list_messages(service, query=arg, max_results=25)
                metas = []
                for m in stubs:
                    full = get_message(service, m["id"])
                    if full:
                        full["_headers"] = parse_headers(full)
                        metas.append(full)
                _last_list = metas
            console.print(f"[cyan]{len(_last_list)} results for: {arg}[/]")
            print_inbox(_last_list)

        # ── read ─────────────────────────────────────────────────────────────
        elif cmd == "read":
            if not arg:
                console.print("[yellow]Usage: read <# or id>[/]"); continue
            meta = resolve(arg)
            if meta:
                print_message(meta)
                mark_read(service, meta["id"])
                meta["labelIds"] = [l for l in meta.get("labelIds", []) if l != "UNREAD"]

        # ── reply ─────────────────────────────────────────────────────────────
        elif cmd == "reply":
            if not arg:
                console.print("[yellow]Usage: reply <# or id>[/]"); continue
            meta = resolve(arg)
            if not meta:
                continue
            h = meta["_headers"]
            console.print(f"[cyan]Replying to:[/] {escape(h.get('from','?'))} — [bold]{escape(h.get('subject',''))}[/bold]")

            # Optional AI draft
            ai_reply = None
            if HAS_OPENAI and os.environ.get("OPENAI_API_KEY"):
                if Confirm.ask("[dim]Generate AI draft reply?[/dim]", default=True):
                    with console.status("[cyan]Drafting with AI…[/]"):
                        ai_reply = ai_draft_reply(h.get("subject",""), get_body(meta), h.get("from",""))
                    if ai_reply:
                        console.print(Panel(escape(ai_reply), title="[cyan]AI Draft[/]", border_style="dim"))
                        if Confirm.ask("Use this draft?", default=True):
                            body = ai_reply
                        else:
                            body = multiline_input()
                    else:
                        console.print("[yellow]AI draft failed, write manually.[/]")
                        body = multiline_input()
            else:
                body = multiline_input()

            if body.strip():
                if Confirm.ask(f"[cyan]Send reply to {escape(h.get('from','?'))}?[/cyan]", default=True):
                    with console.status("[cyan]Sending…[/]"):
                        ok = send_reply(service, meta, body)
                    console.print("[green]✓ Sent![/]" if ok else "[red]✗ Failed.[/]")
            else:
                console.print("[dim]Empty body — cancelled.[/dim]")

        # ── compose ───────────────────────────────────────────────────────────
        elif cmd == "compose":
            to      = Prompt.ask("[cyan]To[/]")
            subject = Prompt.ask("[cyan]Subject[/]")
            body    = multiline_input()
            if body.strip():
                if Confirm.ask(f"[cyan]Send to {escape(to)}?[/cyan]", default=True):
                    with console.status("[cyan]Sending…[/]"):
                        ok = send_new_email(service, to, subject, body)
                    console.print("[green]✓ Sent![/]" if ok else "[red]✗ Failed.[/]")
            else:
                console.print("[dim]Empty body — cancelled.[/dim]")

        # ── delete ────────────────────────────────────────────────────────────
        elif cmd == "delete":
            if not arg:
                console.print("[yellow]Usage: delete <# or id>[/]"); continue
            meta = resolve(arg)
            if meta:
                h = meta["_headers"]
                if Confirm.ask(f"[red]Trash[/red] [bold]{escape(h.get('subject','?'))}[/bold]?", default=False):
                    with console.status("[cyan]Trashing…[/]"):
                        ok = trash_message(service, meta["id"])
                    if ok:
                        console.print("[green]✓ Moved to trash.[/]")
                        _last_list = [m for m in _last_list if m["id"] != meta["id"]]

        # ── archive ───────────────────────────────────────────────────────────
        elif cmd == "archive":
            if not arg:
                console.print("[yellow]Usage: archive <# or id>[/]"); continue
            meta = resolve(arg)
            if meta:
                with console.status("[cyan]Archiving…[/]"):
                    ok = archive_message(service, meta["id"])
                if ok:
                    console.print("[green]✓ Archived.[/]")
                    _last_list = [m for m in _last_list if m["id"] != meta["id"]]

        # ── markread / unread ─────────────────────────────────────────────────
        elif cmd == "markread":
            meta = resolve(arg)
            if meta:
                mark_read(service, meta["id"])
                console.print("[green]✓ Marked as read.[/]")

        elif cmd == "unread":
            meta = resolve(arg)
            if meta:
                mark_unread(service, meta["id"])
                console.print("[green]✓ Marked as unread.[/]")

        # ── bulk ──────────────────────────────────────────────────────────────
        elif cmd == "bulk":
            sub_parts = arg.split(None, 1)
            sub_cmd   = sub_parts[0].lower() if sub_parts else ""
            sub_arg   = sub_parts[1].strip() if len(sub_parts) > 1 else ""

            if sub_cmd not in ("delete", "archive") or not sub_arg:
                console.print("[yellow]Usage: bulk delete <query>  |  bulk archive <query>[/]"); continue

            with console.status(f"[cyan]Finding emails matching '{sub_arg}'…[/]"):
                stubs = list_messages(service, query=sub_arg, max_results=100)

            if not stubs:
                console.print("[dim]No emails found.[/dim]"); continue

            console.print(f"[yellow]Found {len(stubs)} email(s).[/]")
            action_word = "trash" if sub_cmd == "delete" else "archive"
            if Confirm.ask(f"[red]{action_word.upper()}[/red] all {len(stubs)} emails?", default=False):
                with console.status(f"[cyan]Processing…[/]"):
                    done = 0
                    for m in stubs:
                        if sub_cmd == "delete":
                            if trash_message(service, m["id"]):
                                done += 1
                        else:
                            if archive_message(service, m["id"]):
                                done += 1
                console.print(f"[green]✓ {done}/{len(stubs)} {action_word}d.[/]")
                # refresh list
                _last_list = [m for m in _last_list if m["id"] not in {s["id"] for s in stubs}]

        # ── labels ────────────────────────────────────────────────────────────
        elif cmd == "labels":
            with console.status("[cyan]Loading labels…[/]"):
                labels = get_labels(service)
            table = Table(box=box.SIMPLE, border_style="dim")
            table.add_column("Name", style="cyan")
            table.add_column("ID", style="dim")
            table.add_column("Type", style="dim")
            for l in labels:
                table.add_row(l.get("name",""), l.get("id",""), l.get("type",""))
            console.print(table)

        # ── profile ───────────────────────────────────────────────────────────
        elif cmd == "profile":
            with console.status("[cyan]Loading profile…[/]"):
                p = get_profile(service)
            console.print(Panel(
                f"[cyan]Email:[/]    {p.get('emailAddress','?')}\n"
                f"[cyan]Messages:[/] {p.get('messagesTotal','?'):,}\n"
                f"[cyan]Threads:[/]  {p.get('threadsTotal','?'):,}",
                title="[bold cyan]Account[/]", border_style="cyan"
            ))

        # ── watch toggle ──────────────────────────────────────────────────────
        elif cmd == "watch":
            if watching:
                watcher.stop()
                watcher = Watcher(service, interval=POLL_SECONDS)  # recreate for next toggle
                watching = False
                console.print("[yellow]Watcher paused.[/]")
            else:
                watcher = Watcher(service, interval=POLL_SECONDS)
                watcher.start()
                watching = True
                console.print(f"[green]Watcher active — polling every {POLL_SECONDS}s.[/]")

        # ── interval ──────────────────────────────────────────────────────────
        elif cmd == "interval":
            if arg.isdigit() and int(arg) >= 5:
                POLL_SECONDS = int(arg)
                watcher.interval = POLL_SECONDS
                console.print(f"[green]Poll interval set to {POLL_SECONDS}s.[/]")
            else:
                console.print("[yellow]Usage: interval <seconds> (min 5)[/]")

        # ── clear ─────────────────────────────────────────────────────────────
        elif cmd == "clear":
            console.clear()
            banner()
            console.print(f"[dim]Connected as [bold]{email_addr}[/bold][/dim]")

        # ── help ──────────────────────────────────────────────────────────────
        elif cmd in ("?", "help"):
            help_text()

        # ── quit ──────────────────────────────────────────────────────────────
        elif cmd in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            watcher.stop()
            break

        else:
            console.print(f"[red]Unknown command:[/] {cmd}  — type [bold]?[/bold] for help")


if __name__ == "__main__":
    main()
