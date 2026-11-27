import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default

GMAIL_USER = os.getenv("GMAIL_USER", "your_project_email@gmail.com")
GMAIL_PASS = os.getenv("GMAIL_PASS", "your_app_password")

def send_resolution_email(customer_email, ticket_subject, resolution_reason):
    """
    Dispatches an automated confirmation message notifying the customer 
    that their support issue has been resolved.
    """
    print(f"📤 Preparing resolution email for {customer_email}...")
    
    # Construct standard email container maps
    msg = MIMEMultipart()
    msg['From'] = GMAIL_USER
    msg['To'] = customer_email
    msg['Subject'] = f"RESOLVED: {ticket_subject}"
    
    body = f"""
    Dear Customer,
    
    We are writing to inform you that your request regarding "{ticket_subject}" has been successfully resolved by our dedicated team.
    
    ### Resolution Details:
    {resolution_reason}
    
    Thank you for your patience and for helping us improve our system!
    
    Best regards,
    Automated AI Support Routing Engine
    """
    
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        # Connect to Gmail SMTP servers securely
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(GMAIL_USER, GMAIL_PASS)
        server.sendmail(GMAIL_USER, customer_email, msg.as_string())
        server.quit()
        print(f"✔ Resolution receipt successfully delivered to {customer_email}.")
        return True
    except Exception as e:
        print(f"⚠️ SMTP Connection Failure: {e}")
        print("📝 Logged email message to terminal instead (Local Environment Output Dummy Server Check):")
        print(f"--- OUTBOUND EMAIL SIMULATOR ---\nTo: {customer_email}\nBody: {body}\n--------------------------------")
        return False
