"""
Email Monitor - Connects to IMAP inbox and pulls invoice attachments.
"""

import imaplib
import email
from email.header import decode_header
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

ATTACHMENTS_DIR = Path("attachments")
ATTACHMENTS_DIR.mkdir(exist_ok=True)


def connect_to_mailbox():
    """Connect to the IMAP server and select inbox."""
    server = os.getenv("EMAIL_IMAP_SERVER", "imap.gmail.com")
    address = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")

    if not address or not password:
        raise ValueError("EMAIL_ADDRESS and EMAIL_PASSWORD must be set in .env")

    mail = imaplib.IMAP4_SSL(server)
    mail.login(address, password)
    mail.select("INBOX")
    return mail


def fetch_unread_invoices(mail):
    """Fetch unread emails and extract PDF/image attachments."""
    status, messages = mail.search(None, "UNSEEN")
    if status != "OK":
        return []

    results = []
    for msg_id in messages[0].split():
        status, msg_data = mail.fetch(msg_id, "(RFC822)")
        if status != "OK":
            continue

        raw_email = msg_data[0][1]
        msg = email.message_from_bytes(raw_email)

        subject = ""
        raw_subject = decode_header(msg["Subject"])
        for part, enc in raw_subject:
            if isinstance(part, bytes):
                subject += part.decode(enc or "utf-8")
            else:
                subject += part

        sender = msg.get("From", "")
        date = msg.get("Date", "")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        attachments = []
        for part in msg.walk():
            content_type = part.get_content_type()
            filename = part.get_filename()

            if filename and content_type in (
                "application/pdf",
                "image/png",
                "image/jpeg",
                "image/tiff",
            ):
                safe_name = f"{timestamp}_{filename}"
                filepath = ATTACHMENTS_DIR / safe_name
                filepath.write_bytes(part.get_payload(decode=True))
                attachments.append({
                    "filename": filename,
                    "path": str(filepath),
                    "content_type": content_type,
                })

        if attachments:
            results.append({
                "subject": subject,
                "sender": sender,
                "date": date,
                "attachments": attachments,
            })

    return results


def fetch_invoices():
    """Main entry point: connect, fetch, disconnect."""
    mail = connect_to_mailbox()
    try:
        invoices = fetch_unread_invoices(mail)
        print(f"Found {len(invoices)} emails with invoice attachments")
        return invoices
    finally:
        mail.logout()


if __name__ == "__main__":
    results = fetch_invoices()
    for inv in results:
        print(f"\n📧 {inv['subject']} from {inv['sender']}")
        for att in inv["attachments"]:
            print(f"   📎 {att['filename']} ({att['content_type']})")
