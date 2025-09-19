#!/usr/bin/env python3
"""
send_emails.py

- Reads emails from emails_extracted.txt
- Optionally waits until 09:00 GST (UTC+4) to start sending
- Sends individual emails with an optional CV.pdf attachment
- Logs successes and failures

Edit the CONFIG block below before running.
"""

import sys
import time
import logging
import smtplib
import ssl
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

# ----------------- CONFIG -----------------
SENDER_EMAIL = "akhil200nair@gmail.com"         # <-- change
SENDER_PASSWORD = "lhyl fuyu dhbh ajza"    # <-- change (use App Password for Gmail)
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465         # 465 for SSL, 587 for STARTTLS
USE_SSL = True          # True=SMTP_SSL; False=STARTTLS
EMAILS_FILE = Path(r"C:\Users\Akhil.Nair\Downloads\emails_extracted.txt")   # one email per line
CV_FILENAME = Path(r"C:\Users\Akhil.Nair\Downloads\AkhilNair-CV.pdf")                 # attachment (optional) - put in same folder
BATCH_SIZE = 50
DELAY_BETWEEN_BATCHES = 60     # seconds
DELAY_BETWEEN_EMAILS = 1       # seconds
LOG_SUCCESS = Path("sent_success.log")
LOG_FAIL = Path("sent_failed.log")
TEST_MODE = False             # If True, only send to TEST_EMAILS below (helps test)
TEST_EMAILS = ["akhil200nair@gmail.com"]  # replace with addresses to use while testing
SCHEDULE_TO_9AM_GST = True     # If True, the script will wait until next 09:00 GST (UTC+4) before sending
# Email subject/body (customize)
SUBJECT = "Application for Data Analyst Opportunities – Akhil Nair"
BODY_TEMPLATE = """

Dear Sir/Madam,

I hope you are doing well.

My name is Akhil Nair, and I am reaching out to explore opportunities to contribute my skills as a Data Analyst or Business Analyst within your organization.

I specialize in turning raw data into actionable insights using Power BI and SQL, with hands-on experience building advanced dashboards, complex DAX models, and scalable data pipelines. Having worked closely with business teams, I have developed a strong understanding of how analytics can drive revenue growth, improve decision-making, and uncover hidden opportunities.

While my core expertise lies in data analytics, I am also deeply passionate about AI and Machine Learning, and I am continuously learning to combine predictive modeling with business analytics to deliver even more strategic value.

I would be truly grateful if you could consider my profile for any suitable openings, or keep it on file for future opportunities. Please find my CV attached for your reference.

Thank you for your time and consideration. I would be delighted to connect and discuss how I can add value to your team.

Best regards,  
**Akhil Nair**  
📞 +971 50 518 9079 
🔗 https://www.linkedin.com/in/akhilnair-akn/
📩 akhil200nair@gmail.com
"""
# ------------------------------------------

# Basic checks
if not EMAILS_FILE.exists():
    print(f"ERROR: Emails file not found: {EMAILS_FILE.resolve()}")
    sys.exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def load_emails(path):
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="ignore").splitlines()]
    emails = [l.lower() for l in lines if l and "@" in l]
    # dedupe preserving order
    seen = set()
    out = []
    for e in emails:
        if e not in seen:
            seen.add(e)
            out.append(e)
    return out



def attach_cv_if_exists(msg):
    if CV_FILENAME.exists():
        try:
            with open(CV_FILENAME, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{CV_FILENAME.name}"')
            msg.attach(part)
            return True
        except Exception as e:
            logging.warning(f"Failed to attach CV ({CV_FILENAME}): {e}")
            return False
    else:
        logging.info(f"No CV found at {CV_FILENAME}. Continuing without attachment.")
        return False

def create_message(sender, recipient, subject, body):
    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    return msg

def send_batch(emails, server):
    sent = 0
    failed = 0
    for recipient in emails:
        # personalisation placeholder: we don't have recipient name; you can customize as needed.
        body = BODY_TEMPLATE
        # Optionally replace placeholders if you have them:
        # body = body.replace("[Recipient Name or Sir/Madam]", "Sir/Madam")  # example
        msg = create_message(SENDER_EMAIL, recipient, SUBJECT, body)
        attach_cv_if_exists(msg)
        try:
            server.sendmail(SENDER_EMAIL, recipient, msg.as_string())
            LOG_SUCCESS.write_text(LOG_SUCCESS.read_text(encoding="utf-8", errors="ignore") + recipient + "\n" if LOG_SUCCESS.exists() else recipient + "\n", encoding="utf-8")
            sent += 1
            logging.info(f"Sent to: {recipient}")
        except Exception as e:
            LOG_FAIL.write_text(LOG_FAIL.read_text(encoding="utf-8", errors="ignore") + recipient + " | " + str(e) + "\n" if LOG_FAIL.exists() else recipient + " | " + str(e) + "\n", encoding="utf-8")
            failed += 1
            logging.error(f"Failed to send to {recipient}: {e}")
        time.sleep(DELAY_BETWEEN_EMAILS)
    return sent, failed

def main():
    all_emails = load_emails(EMAILS_FILE)
    if TEST_MODE:
        # Use only TEST_EMAILS when testing
        logging.info("TEST_MODE is ON. Overriding recipients with TEST_EMAILS.")
        recipients = TEST_EMAILS
    else:
        recipients = all_emails

    if not recipients:
        logging.info("No recipients to send to after loading list. Exiting.")
        return

    logging.info(f"Recipients to process: {len(recipients)}")

   

    # Connect to SMTP
    ctx = ssl.create_default_context()
    try:
        if USE_SSL:
            server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=60)
        else:
            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=60)
            server.ehlo()
            server.starttls(context=ctx)
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
    except Exception as e:
        logging.error(f"Failed to connect/login to SMTP server: {e}")
        sys.exit(1)

    total = len(recipients)
    sent_total = 0
    failed_total = 0
    try:
        for i in range(0, total, BATCH_SIZE):
            batch = recipients[i:i+BATCH_SIZE]
            logging.info(f"Sending batch {i//BATCH_SIZE + 1} of {((total-1)//BATCH_SIZE)+1} ({len(batch)} emails)...")
            s, f = send_batch(batch, server)
            sent_total += s
            failed_total += f
            # don't sleep after last batch
            if i + BATCH_SIZE < total:
                logging.info(f"Batch complete. Sleeping for {DELAY_BETWEEN_BATCHES} seconds before next batch...")
                time.sleep(DELAY_BETWEEN_BATCHES)
    finally:
        try:
            server.quit()
        except Exception:
            pass

    logging.info(f"Done. Sent: {sent_total}. Failed: {failed_total}. Check {LOG_SUCCESS} and {LOG_FAIL} for details.")

if __name__ == "__main__":
    main()
