import sys
import time
import os
import re
import imaplib
import email
from email.header import decode_header
from datetime import datetime
from database.connection import get_db_session
from database.models import Ticket
from ai_engine.predictor import predict_email_routing

# Basic Configuration Hooks (Populate these in config.py or env vars later)
# GMAIL_USER = os.getenv("GMAIL_USER", "your_project_email@gmail.com")
# GMAIL_PASS = os.getenv("GMAIL_PASS", "your_app_password")  # Use Google App Passwords

GMAIL_USER = os.getenv("GMAIL_USER", "framespot14@gmail.com")
GMAIL_PASS = os.getenv("GMAIL_PASS", "rddg yaee ybhh wnik")

POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "1800"))
USE_MOCK_FALLBACK = os.getenv("USE_MOCK_FALLBACK", "false").lower() == "true"

PROMO_SENDER_PATTERNS = [
    r"\bnoreply\b",
    r"\bno-reply\b",
    r"\bnewsletter\b",
    r"\bmarketing\b",
    r"\bpromotions?\b",
    r"\bpromo\b",
    r"\bdeals?\b",
    r"\boffers?\b",
    r"\bdigest\b",
]

PROMO_TEXT_PATTERNS = [
    r"\bunsubscribe\b",
    r"\bmanage preferences\b",
    r"\bopt[\s-]?out\b",
    r"\bview in browser\b",
    r"\b\d+\s*%\s*off\b",
    r"\bflash sale\b",
    r"\bspecial offer\b",
    r"\blimited[\s-]?time offer\b",
    r"\bexclusive deal\b",
    r"\bpromo code\b",
    r"\bcoupon\b",
    r"\bclearance sale\b",
    r"\bshop now\b",
    r"\bbuy now\b",
    r"\bclaim your\b",
]


def _decode_mime_header(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for part, encoding in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(encoding or "utf-8", errors="ignore"))
        else:
            decoded.append(str(part))
    return "".join(decoded).strip()


def is_promotional_email(msg, sender: str, subject: str, body: str) -> bool:
    """Returns True if the email appears to be a promotion, newsletter, or marketing blast."""
    # 1. Check standard bulk/newsletter email headers
    if msg.get("List-Unsubscribe") or msg.get("X-Campaign") or msg.get("X-Mailer-Campaign"):
        return True

    precedence = str(msg.get("Precedence", "")).lower()
    if precedence in {"bulk", "list", "junk"}:
        return True

    # 2. Check sender address for common automated/marketing patterns
    sender_lower = (sender or "").lower()
    if any(re.search(pat, sender_lower) for pat in PROMO_SENDER_PATTERNS):
        return True

    # 3. Check subject + body for promotional keywords/offers
    combined_text = f"{subject or ''} {body or ''}".lower()
    promo_hits = sum(1 for pat in PROMO_TEXT_PATTERNS if re.search(pat, combined_text))

    # Unsubscribe + marketing phrasing strongly indicates a promotion/newsletter
    if "unsubscribe" in combined_text and promo_hits >= 1:
        return True

    # Multiple promotional/sales-blast phrases together
    if promo_hits >= 2:
        return True

    return False


def _extract_body(msg) -> str:
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", "")).lower()
            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")
                    break
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode(errors="ignore")
    return body.strip()


def generate_mock_incoming_emails():
    """Generates realistic e-commerce customer emails matching your 5 departments."""
    return [
        {
            "sender": "priya.sharma@example.com",
            "subject": "Delayed shipment for Order #ORD-88219",
            "body": "Hello, my order was supposed to arrive three days ago according to the tracking details. The tracking status has been stuck at the transit hub with no movement. Can you please check with the shipping courier and update me on when it will reach Mumbai?"
        },
        {
            "sender": "ananya.kulkarni@example.com",
            "subject": "Wrong size delivered and item damaged on arrival",
            "body": "Hi team, I received the wrong size and the outer box arrived damaged. I would like to initiate a return and exchange through the warehouse process."
        },
        {
            "sender": "rahul.verma@example.com",
            "subject": "Double charged on my credit card for invoice #INV-4059",
            "body": "Hi finance team, my visa card statement shows two identical debit transactions for last week's purchase. I would like to request an immediate refund and verification of this duplicate charge."
        },
        {
            "sender": "sneha.patel@example.com",
            "subject": "App crashes and buttons unresponsive on checkout",
            "body": "Hello support, your mobile app keeps freezing and crashing every single time I try to complete my payment on the checkout screen. The error code points to a login timeout bug. Please fix this critical issue immediately!"
        },
        {
            "sender": "amit.deshmukh@enterprise.com",
            "subject": "Inquiry about bulk corporate discounting and custom catalog orders",
            "body": "Hello sales team, our organization is looking to purchase 150+ units for an upcoming corporate order. Could we set up a call this week to discuss bulk pricing tiers and pre-order availability?"
        }
    ]

def fetch_and_store_emails():
    """Fetches UNSEEN emails, classifies them, stores tickets, and marks processed emails as \\Seen."""
    if not GMAIL_USER or not GMAIL_PASS:
        print(
            "⚠️ GMAIL_USER or GMAIL_PASS environment variables are not set."
            " Skipping live IMAP fetch."
        )
        if USE_MOCK_FALLBACK:
            _store_email_items(generate_mock_incoming_emails(), mark_seen_ids=None)
        return

    mail = None
    try:
        print("🔌 Connecting to Gmail IMAP servers...")
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(GMAIL_USER, GMAIL_PASS)
        mail.select("inbox")

        status, response = mail.search(None, "UNSEEN")
        if status != "OK" or not response or not response[0]:
            print("📭 Inbox clean. No new unread customer emails found.")
            return

        email_ids = response[0].split()
        if not email_ids:
            print("📭 Inbox clean. No new unread customer emails found.")
            return

        tickets_to_create = []
        seen_candidates = []

        for e_id in email_ids:
            fetch_status, msg_data = mail.fetch(e_id, "(RFC822)")
            if fetch_status != "OK" or not msg_data:
                continue

            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    sender = _decode_mime_header(msg.get("from"))
                    subject = _decode_mime_header(msg.get("subject"))
                    body = _extract_body(msg)

                    if is_promotional_email(msg, sender, subject, body):
                        print(
                            f"🚫 Skipped promotional email from [{sender}] | Subject:"
                            f" {subject}"
                        )
                        mail.store(e_id, "+FLAGS", "\\Seen")
                        continue

                    tickets_to_create.append({
                        "sender": sender,
                        "subject": subject or "No Subject",
                        "body": body or subject,
                    })
                    seen_candidates.append(e_id)

        if tickets_to_create:
            stored_count = _store_email_items(tickets_to_create)
            if stored_count > 0:
                for e_id in seen_candidates:
                    mail.store(e_id, "+FLAGS", "\\Seen")

    except Exception as e:
        print(f"⚠️ Gmail IMAP Error: {e}")
        if USE_MOCK_FALLBACK:
            print("💡 USE_MOCK_FALLBACK is true; inserting mock emails for testing...")
            _store_email_items(generate_mock_incoming_emails())
    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass


def _store_email_items(email_items: list[dict]) -> int:
    db_session = get_db_session()
    created = 0
    try:
        for mail_item in email_items:
            predicted_dept, predicted_prio = predict_email_routing(mail_item["body"])
            new_ticket = Ticket(
                sender=mail_item["sender"],
                subject=mail_item["subject"],
                body=mail_item["body"],
                assigned_department=predicted_dept,
                priority=predicted_prio,
                status="Assigned",
                arrival_time=datetime.now(),
            )
            db_session.add(new_ticket)
            created += 1
            print(
                f"📥 Routed email from [{mail_item['sender']}] ->"
                f" [{predicted_dept}] (Priority: {predicted_prio})"
            )

        db_session.commit()
        return created
    except Exception as e:
        db_session.rollback()
        print(f"❌ Database error while storing tickets: {e}")
        return 0
    finally:
        db_session.close()

     
if __name__ == "__main__":
    if "--once" in sys.argv:
        fetch_and_store_emails()
    else:
        print(
            "🏃 Starting Background Email Automation Worker"
            f" (interval={POLL_INTERVAL_SECONDS}s)..."
        )
        while True:
            try:
                fetch_and_store_emails()
            except Exception as loop_err:
                print(f"⚠️ Unexpected worker loop error: {loop_err}")
            print(
                f"⏳ Sleeping for {POLL_INTERVAL_SECONDS} seconds before next inbox"
                " check..."
            )
            time.sleep(POLL_INTERVAL_SECONDS)

