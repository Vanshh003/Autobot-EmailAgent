# outreach.py
import csv
import os
import time
import logging
from datetime import datetime
from email.message import EmailMessage
import smtplib

from dotenv import load_dotenv
from jinja2 import Template
from tqdm import tqdm
from openai import OpenAI

# -----------------------------
# Load Environment Variables
# -----------------------------

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
RATE_LIMIT_SECONDS = float(os.getenv("RATE_LIMIT_SECONDS", "10"))
FROM_NAME = os.getenv("FROM_NAME", SENDER_EMAIL)
LOG_FILE = os.getenv("LOG_FILE", "outreach_log.csv")
USE_OPENAI = os.getenv("USE_OPENAI", "true").lower() in ("1", "true", "yes")

client = None
if OPENAI_API_KEY and USE_OPENAI:
    client = OpenAI(api_key=OPENAI_API_KEY)

# -----------------------------
# Logging Setup
# -----------------------------

logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s %(levelname)s: %(message)s"
)

# -----------------------------
# Base Templates
# -----------------------------

BODY_TEMPLATE = """Hi {{ name }},

I hope you're doing well. I'm reaching out regarding potential AI/ML internship opportunities at {{ company }}.

I've worked on projects involving autonomous agents, workflow automation, and LLM-powered systems, and I believe my skills could align well with open roles at {{ company }}.

If possible, I’d appreciate a quick 10–15 minute conversation to understand whether there’s a mutual fit.

Thanks for your time,
{{ from_name }}
"""

SUBJECT_TEMPLATE = "AI/ML internship — quick chat about opportunities at {{ company }}"

# -----------------------------
# Functions
# -----------------------------

def load_contacts(csv_path):
    contacts = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if not r.get("email"): 
                continue
            contacts.append({
                "email": r["email"].strip(),
                "name": (r.get("name") or "").strip(),
                "company": (r.get("company") or "").strip(),
            })
    return contacts


def load_job_description(path="job_description.txt"):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()
            if text:
                return text
    return None


def summarize_jd(jd_text):
    if not client:
        return None

    prompt = f"""
Summarize this job description into:
- Key responsibilities
- Required skills
- Preferred skills
- What a strong candidate should highlight in outreach

Job Description:
{jd_text}
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You analyze job descriptions."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=300,
            temperature=0.3,
        )
        return resp.choices[0].message["content"].strip()
    except Exception as e:
        logging.warning(f"JD summarization failed: {e}")
        return None


def generate_email(contact, jd_summary=None, tone="polite", max_tokens=250):
    """
    If OpenAI is available → JD-aware personalization.
    Otherwise → fallback to Jinja base template.
    """
    global USE_OPENAI

    ctx = {
        "name": contact.get("name") or "there",
        "company": contact.get("company") or "",
        "from_name": FROM_NAME,
    }

    base_body = Template(BODY_TEMPLATE).render(**ctx)
    subject = Template(SUBJECT_TEMPLATE).render(**ctx)

    # Fallback if OpenAI disabled / unavailable
    if not (USE_OPENAI and client):
        return subject, base_body

    # JD-aware or generic personalization
    if jd_summary:
        user_prompt = f"""
Use the following job description summary to personalize this outreach email.

JD Summary:
{jd_summary}

Recipient:
Name: {ctx['name']}
Company: {ctx['company']}

Base Email:
{base_body}

Tone: {tone}

Output only the final improved email body.
"""
    else:
        user_prompt = f"""
Improve and personalize the following outreach email.

Recipient:
Name: {ctx['name']}
Company: {ctx['company']}

Base Email:
{base_body}

Tone: {tone}

Output only the final email body.
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You personalize outreach emails concisely and professionally."},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.6,
        )
        body = resp.choices[0].message["content"].strip()
        return subject, body

    except Exception as e:
        msg = str(e)
        logging.warning(f"OpenAI personalization failed: {msg}. Using base template.")

        # If quota issues → disable OpenAI for rest of run
        if "insufficient_quota" in msg or "429" in msg:
            logging.warning("Disabling OpenAI for the remainder of the run.")
            USE_OPENAI = False

        return subject, base_body


def init_smtp():
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.ehlo()
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    return server


def send_email(smtp_conn, to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = f"{FROM_NAME} <{SENDER_EMAIL}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    smtp_conn.send_message(msg)


def log_result(contact, status, note=""):
    file_exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["email", "name", "company", "status", "timestamp", "note"])
        writer.writerow([
            contact.get("email"),
            contact.get("name"),
            contact.get("company"),
            status,
            datetime.utcnow().isoformat(),
            note
        ])

# -----------------------------
# Main Agent Flow
# -----------------------------

def main(csv_path="contacts.csv", send=False, tone="polite"):
    contacts = load_contacts(csv_path)
    if not contacts:
        logging.error("No contacts found.")
        return

    logging.info(f"Loaded {len(contacts)} contacts.")

    jd_text = load_job_description()
    jd_summary = summarize_jd(jd_text) if jd_text else None

    if jd_summary:
        logging.info("JD detected → using JD-aware personalization.")
    else:
        logging.info("No JD provided → using generic personalization.")

    smtp_conn = None
    if send:
        logging.info("Initializing SMTP...")
        smtp_conn = init_smtp()
        logging.info("SMTP connected.")
    else:
        logging.info("DRY RUN: No emails will be sent.")

    try:
        for contact in tqdm(contacts, desc="Processing contacts"):
            subject, body = generate_email(contact, jd_summary=jd_summary, tone=tone)

            if not send:
                logging.info(f"[DRY RUN] {contact['email']} ← {subject}")
                log_result(contact, "PREPARED", "dry_run")
                continue

            try:
                send_email(smtp_conn, contact["email"], subject, body)
                logging.info(f"Sent → {contact['email']}")
                log_result(contact, "SENT")
            except Exception as e:
                logging.error(f"Failed to send to {contact['email']}: {e}")
                log_result(contact, "FAILED", str(e))

            time.sleep(RATE_LIMIT_SECONDS)

    finally:
        if smtp_conn:
            try:
                smtp_conn.quit()
            except:
                pass


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Autonomous Recruiter Outreach Agent")
    parser.add_argument("--csv", default="contacts.csv")
    parser.add_argument("--send", action="store_true", help="Actually send emails")
    parser.add_argument("--tone", default="polite", help="Email tone style")

    args = parser.parse_args()
    main(csv_path=args.csv, send=args.send, tone=args.tone)
