import time
import os
import imaplib
import email
from datetime import datetime
from database.connection import get_db_session
from database.models import Ticket
from ai_engine.predictor import predict_email_routing

# Basic Configuration Hooks (Populate these in config.py or env vars later)
GMAIL_USER = os.getenv("GMAIL_USER", "framespot14@gmail.com")
GMAIL_PASS = os.getenv("GMAIL_PASS", "rddg yaee ybhh wnik") # Use Google App Passwords

def fetch_live_emails():
    """Attempts to fetch real unread emails from your Gmail Inbox via IMAP."""
    print("🔌 Connecting to Gmail IMAP servers...")
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(GMAIL_USER, GMAIL_PASS)
        mail.select("inbox")
        
        # Search for all unread ("UNSEEN") messages
        status, response = mail.search(None, "UNSEEN")
        if status != "OK":
            return []
        
        email_ids = response[0].split()
        if not email_ids:
            print("📭 Inbox clean. No new unread customer emails found.")
            return []
            
        new_tickets = []
        for e_id in email_ids:
            # Fetch full message body layout structures
            status, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    sender = msg["from", "Unknown Sender"]
                    subject = msg["subject", "No Subject"]
                    
                    # Extract string bodies safely from parts payload
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            # if part.get_content_type() == "text/plain":
                            #     body = part.get_payload(decode=True).decode()
                            #     break
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))
                            if content_type == "text/plain" and "attachment" not in content_disposition:
                                payload = part.get_payload(decode=True)
                                if payload:
                                    body = payload.decode(errors="ignore")
                                    break
                    else:
                        # body = msg.get_payload(decode=True).decode()
                        
                        payload = msg.get_payload(decode=True)
                        if payload:
                            body = payload.decode(errors="ignore")
                        
                    new_tickets.append({"sender": sender, "subject": subject, "body": body.strip() or subject})
                    
        return new_tickets
    except Exception as e:
        print(f"⚠️ Gmail Connection Refused: {e}")
        print("💡 Falling back to synthetic mock email simulation mode for testing...")
        return generate_mock_incoming_emails()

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

def process_and_route_emails():
    """Orchestrates the background worker pipeline."""
    db_session = get_db_session()
    raw_emails = fetch_live_emails()
    
    for mail_item in raw_emails:
        # Feed text to your AI Model
        predicted_dept, predicted_prio = predict_email_routing(mail_item["body"])
        
        # Map fields to database schema entry
        new_ticket = Ticket(
            sender=mail_item["sender"],
            subject=mail_item["subject"],
            body=mail_item["body"],
            assigned_department=predicted_dept,
            priority=predicted_prio,
            status="Assigned",
            arrival_time=datetime.now()
        )
        
        db_session.add(new_ticket)
        print(f"📥 Successfully routed email from [{mail_item['sender']}] to [{predicted_dept}] Queue (Priority: {predicted_prio}).")
        
    db_session.commit()
    db_session.close()

if __name__ == "__main__":
    print("🏃 Starting Background Email Automation Worker...")
    try:
        while True:
            process_and_route_emails()
            print("⏳ Sleeping for 30 minutes before checking inbox again... (Press Ctrl+C to stop)")
            time.sleep(1800)
    except KeyboardInterrupt:
        print("\n🛑 Background worker stopped safely.")