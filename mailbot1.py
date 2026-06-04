#!/usr/bin/env python3

import os
import time
import base64
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

TOKEN_FILE = os.path.expanduser("~/.mailbot_token.json")
CREDS_FILE = os.path.expanduser("~/.mailbot_credentials.json")


# ---------------- AUTH ----------------

def get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

            creds = flow.run_local_server(
                port=0,
                open_browser=False
            )

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return creds


# ---------------- SERVICE ----------------

def get_service():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)


# ---------------- MAIL LOGIC ----------------

def list_unread(service):
    return service.users().messages().list(
        userId="me",
        q="in:inbox is:unread",
        maxResults=10
    ).execute().get("messages", [])


def trash(service, msg_id):
    service.users().messages().trash(userId="me", id=msg_id).execute()


def mark_read(service, msg_id):
    service.users().messages().modify(
        userId="me",
        id=msg_id,
        body={"removeLabelIds": ["UNREAD"]}
    ).execute()


# ---------------- MAIN LOOP ----------------

    try:
        full = get_message(service, msg_id)
        if not full:
            return

        full["_headers"] = parse_headers(full)

        # INTELLIGENCE PIPELINE ENTRY
        intelligent_process_email(service, full)

        seen.add(msg_id)

    except Exception as e:
        print("BRIDGE ERROR:", e)


def main():
    service = get_service()
    seen = set()
    _mailbot_fixed_loop(service, seen)
    service = get_service()

    print("MailBot ACTIVE — watching inbox...")

    seen = set()

    while True:
        try:
            msgs = list_unread(service)

            for m in msgs:
                msg_id = m["id"]

                if msg_id in seen:
                    continue

                
print("NEW EMAIL:", msg_id)
full = get_message(service, msg_id)
full["_headers"] = parse_headers(full)
intelligent_process_email(service, full)
mark_read(service, msg_id)


                # auto actions (safe starter behavior)
                mark_read(service, msg_id)

                # OPTIONAL: auto delete
                # trash(service, msg_id)

                seen.add(msg_id)

            time.sleep(10)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)


if __name__ == "__main__":
    main()

# ─────────────────────────────────────────────
# EMAIL INTELLIGENCE LAYER (ADD-ON)
# ─────────────────────────────────────────────

def classify_email(headers, snippet):
    frm = headers.get("from", "").lower()
    subj = headers.get("subject", "").lower()
    text = frm + " " + subj + " " + snippet.lower()

    # deletion rules
    if "unsubscribe" in text or "newsletter" in text:
        return "TRASH"
    if "no-reply" in text or "noreply" in text:
        return "TRASH"
    if "promo" in text or "promotion" in text:
        return "TRASH"

    # finance
    if any(k in text for k in ["invoice", "receipt", "payment", "bank", "stripe"]):
        return "FINANCE"

    # personal
    if any(k in frm for k in ["gmail.com", "yahoo", "icloud", "outlook"]):
        return "PERSONAL"

    return "WORK"


# ─────────────────────────────────────────────
# EMAIL PROCESSOR (ADD-ON LOGIC)
# ─────────────────────────────────────────────

def process_email(service, msg):
    headers = msg.get("_headers", {})
    label = classify_email(headers, msg.get("snippet", ""))

    msg_id = msg["id"]

    if label == "TRASH":
        service.users().messages().trash(userId="me", id=msg_id).execute()
        return

    if label == "FINANCE":
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"addLabelIds": ["Label_1"]}
        ).execute()

    elif label == "PERSONAL":
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"addLabelIds": ["Label_2"]}
        ).execute()

    service.users().messages().modify(
        userId="me",
        id=msg_id,
        body={"removeLabelIds": ["UNREAD"]}
    ).execute()


# ─────────────────────────────────────────────
# INBOX PROCESS LOOP (ADD-ON PATCH LAYER)
# ─────────────────────────────────────────────

def extract_intent(headers, snippet):
    frm = headers.get("from", "").lower()
    subj = headers.get("subject", "").lower()
    text = (frm + " " + subj + " " + snippet.lower())

    # SPAM / PROMO
    if any(k in text for k in ["unsubscribe", "newsletter", "promo", "promotion", "deal", "sale"]):
        return {
            "intent": "PROMOTION",
            "urgency": 0,
            "action_required": False,
            "reply_needed": False
        }

    # NO REPLY BOT TRAFFIC
    if "no-reply" in text or "noreply" in text:
        return {
            "intent": "INFO_ONLY",
            "urgency": 0,
            "action_required": False,
            "reply_needed": False
        }

    # FINANCE / INVOICE
    if any(k in text for k in ["invoice", "receipt", "payment due", "billing", "stripe", "bank"]):
        return {
            "intent": "INVOICE_PAYMENT",
            "urgency": 3,
            "action_required": True,
            "reply_needed": True
        }

    # MEETING / SCHEDULING
    if any(k in text for k in ["meeting", "schedule", "call", "zoom", "appointment", "availability"]):
        return {
            "intent": "MEETING_REQUEST",
            "urgency": 2,
            "action_required": True,
            "reply_needed": True
        }

    # FOLLOW-UP / HUMAN REQUEST
    if any(k in text for k in ["following up", "follow up", "just checking", "any update", "status"]):
        return {
            "intent": "FOLLOW_UP",
            "urgency": 2,
            "action_required": True,
            "reply_needed": True
        }

    # SUPPORT / PROBLEM
    if any(k in text for k in ["help", "issue", "error", "problem", "support"]):
        return {
            "intent": "SUPPORT_REQUEST",
            "urgency": 3,
            "action_required": True,
            "reply_needed": True
        }

    # DEFAULT HUMAN EMAIL
    return {
        "intent": "INFO_ONLY",
        "urgency": 1,
        "action_required": False,
        "reply_needed": False
    }


# ─────────────────────────────────────────────
# INTELLIGENCE PROCESSOR LAYER (ADD-ON)
# ─────────────────────────────────────────────

def intelligent_process_email(service, msg):
    headers = msg.get("_headers", {})
    snippet = msg.get("snippet", "")

    intent_data = extract_intent(headers, snippet)

    msg_id = msg["id"]

    # AUTO TRASH PROMO/SPAM
    if intent_data["intent"] == "PROMOTION":
        service.users().messages().trash(userId="me", id=msg_id).execute()
        return

    # LABELING STRATEGY
    if intent_data["intent"] == "INVOICE_PAYMENT":
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"addLabelIds": ["Label_1"]}
        ).execute()

    elif intent_data["intent"] == "MEETING_REQUEST":
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"addLabelIds": ["Label_2"]}
        ).execute()

    elif intent_data["intent"] == "FOLLOW_UP":
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"addLabelIds": ["Label_3"]}
        ).execute()

    # MARK READ AFTER PROCESSING
    service.users().messages().modify(
        userId="me",
        id=msg_id,
        body={"removeLabelIds": ["UNREAD"]}
    ).execute()

    # DEBUG OUTPUT (OPTIONAL SIGNAL VISIBILITY)
    print(f"[INTENT] {intent_data['intent']} | URGENCY={intent_data['urgency']} | {msg_id}")


# ─────────────────────────────────────────────
# SWITCH TO INTELLIGENT MODE LOOP (ADD-ON)
# ─────────────────────────────────────────────

def _mailbot_process_loop_patch(msgs, service, seen):
    for m in msgs:
        msg_id = m["id"]

        if msg_id in seen:
            continue

        full = get_message(service, msg_id)
        if not full:
            continue

        full["_headers"] = parse_headers(full)

        # >>> THIS IS THE UPGRADE POINT <<<
        intelligent_process_email(service, full)

        seen.add(msg_id)


# ─────────────────────────────────────────────
# OPENROUTER AI ENGINE
# ─────────────────────────────────────────────

import requests

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

def ai_semantic_analyze(headers, snippet):

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        return {
            "intent": "UNKNOWN",
            "summary": snippet[:120],
            "urgency": 1,
            "action_items": [],
            "reply_needed": False
        }

    prompt = f"""
Analyze this email.

Return JSON only.

Fields:
intent
urgency
reply_needed
summary
action_items

FROM: {headers.get('from','')}
SUBJECT: {headers.get('subject','')}
BODY: {snippet[:3000]}
"""

    try:

        r = requests.post(
            OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-4o-mini",
                "messages": [
                    {
                        "role": "system",
                        "content": "Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            },
            timeout=60
        )

        data = r.json()

        content = (
            data["choices"][0]["message"]["content"]
        )

        import json

        return json.loads(content)

    except Exception as e:

        return {
            "intent": "ERROR",
            "summary": str(e),
            "urgency": 1,
            "action_items": [],
            "reply_needed": False
        }


# ─────────────────────────────────────────────
# WATCHER → AI BRIDGE
# ─────────────────────────────────────────────

def watcher_process_message(service, msg_id):

    full = get_message(service, msg_id)

    if not full:
        return

    try:
        full["_headers"] = parse_headers(full)
    except Exception:
        full["_headers"] = {}

    process_email_ai(service, full)


# ─────────────────────────────────────────────
# MAILBOT INTELLIGENT BRIDGE (MISSING FUNCTION FIX)
# ─────────────────────────────────────────────





def get_message(service, msg_id):
    return service.users().messages().get(
        userId="me",
        id=msg_id,
        format="full"
    ).execute()

# ─────────────────────────────────────────────
# 🔥 MAILBOT SAFE RUNTIME BRIDGE (NON-DESTRUCTIVE)
# ─────────────────────────────────────────────

def mailbot_intelligent_bridge(service, msg_id, seen):
    """
    SAFE fallback bridge:
    ensures missing dependency errors do not crash watcher
    """

    try:
        full = get_message(service, msg_id)

        if not full:
            return

        full["_headers"] = parse_headers(full)

        # if intelligent engine exists, use it
        if "intelligent_process_email" in globals():
            intelligent_process_email(service, full)
        elif "process_email" in globals():
            process_email(service, full)

        seen.add(msg_id)

    except Exception as e:
        print("BRIDGE ERROR:", e)


# ─────────────────────────────────────────────
# 🔥 SAFETY FALLBACK WRAPPER (NO CORE CHANGES)
# ─────────────────────────────────────────────

def safe_process_loop(msgs, service, seen):
    for m in msgs:
        msg_id = m["id"]

        if msg_id in seen:
            continue

        print("NEW EMAIL:", msg_id)

        mailbot_intelligent_bridge(service, msg_id, seen)

        try:
            mark_read(service, msg_id)
        except:
            pass

        seen.add(msg_id)

# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# 🔧 SAFE LOOP REPAIR (REBUILDS EXECUTION PATH)
# ─────────────────────────────────────────────

def _mailbot_fixed_loop(service, seen):
    print("MailBot ACTIVE — watching inbox...")

    while True:
        try:
            msgs = list_unread(service)

            for m in msgs:
                msg_id = m["id"]

                if msg_id in seen:
                    continue

                print("NEW EMAIL:", msg_id)

                try:
                    full = get_message(service, msg_id)
                    full["_headers"] = parse_headers(full)
                    intelligent_process_email(service, full)
                except Exception as e:
                    print("PROCESS ERROR:", e)

                try:
                    mark_read(service, msg_id)
                except:
                    pass

                seen.add(msg_id)

            time.sleep(10)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)

# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# ⚡ MAILBOT PRODUCTION SAFE CLEAN ENGINE
# ─────────────────────────────────────────────

DELETE_MODE = False   # ⚠️ safety switch (default OFF)

def ai_classify_safe(headers, snippet):
    text = (headers.get("from","") + " " +
            headers.get("subject","") + " " +
            snippet).lower()

    if any(x in text for x in ["unsubscribe", "newsletter", "promo", "promotion"]):
        return "TRASH"

    if any(x in text for x in ["invoice", "receipt", "payment", "bank", "stripe"]):
        return "FINANCE"

    if "meeting" in text or "schedule" in text:
        return "WORK"

    return "PERSONAL"


def process_mailbot_v2(service, msg_id, seen):
    try:
        msg = get_message(service, msg_id)
        if not msg:
            return

        headers = parse_headers(msg)
        snippet = msg.get("snippet", "")

        label = ai_classify_safe(headers, snippet)

        print(f"[AI] {label} | {msg_id}")

        # TRASH RULES (SAFE)
        if label == "TRASH":
            if DELETE_MODE:
                service.users().messages().trash(
                    userId="me",
                    id=msg_id
                ).execute()

        # FINANCE LABEL
        elif label == "FINANCE":
            service.users().messages().modify(
                userId="me",
                id=msg_id,
                body={"addLabelIds": ["Label_1"]}
            ).execute()

        # MARK READ ALWAYS
        service.users().messages().modify(
            userId="me",
            id=msg_id,
            body={"removeLabelIds": ["UNREAD"]}
        ).execute()

        seen.add(msg_id)

    except Exception as e:
        print("MAILBOT V2 ERROR:", e)


def mailbot_safe_loop(service):
    seen = set()

    print("MailBot PRO ENGINE ACTIVE")

    while True:
        try:
            msgs = list_unread(service)

            for m in msgs:
                msg_id = m["id"]

                if msg_id in seen:
                    continue

                print("NEW EMAIL:", msg_id)

                process_mailbot_v2(service, msg_id, seen)

            time.sleep(8)

        except Exception as e:
            print("LOOP ERROR:", e)
            time.sleep(5)

# ─────────────────────────────────────────────
# SAFE ENTRYPOINT OVERRIDE (DO NOT TOUCH CORE)
# ─────────────────────────────────────────────

def main():
    service = get_service()
    mailbot_safe_loop(service)

# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# ⚡ MAILBOT EMPTY INBOX MODE (SAFE AUTODELETE)
# ─────────────────────────────────────────────

EMPTY_INBOX_MODE = True  # safe global switch

def should_delete(label, headers):
    frm = headers.get("from", "").lower()

    if label == "FINANCE":
        return False

    if "bank" in frm or "stripe" in frm:
        return False

    if label == "TRASH":
        return True

    # aggressive cleanup mode
    if EMPTY_INBOX_MODE:
        return True

    return False


def process_mailbot_delete_engine(service, msg_id, headers, label, seen):
    try:
        if should_delete(label, headers):
            service.users().messages().trash(
                userId="me",
                id=msg_id
            ).execute()
            print("DELETED:", msg_id)
        else:
            service.users().messages().modify(
                userId="me",
                id=msg_id,
                body={"removeLabelIds": ["UNREAD"]}
            ).execute()
            print("KEPT:", msg_id)

        seen.add(msg_id)

    except Exception as e:
        print("DELETE ENGINE ERROR:", e)

# ─────────────────────────────────────────────
