# outreach.py
import csv
import time
import os
import logging
from datetime import datetime
from email.message import EmailMessage
import smtplib
from jinja2 import Template
from dotenv import load_dotenv
from tqdm import tqdm


# Load env
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
RATE_LIMIT_SECONDS = float(os.getenv("RATE_LIMIT_SECONDS", "10"))
FROM_NAME = os.getenv("FROM_NAME", SENDER_EMAIL)
LOG_FILE = os.getenv("LOG_FILE", "outreach_log.csv")

if not (OPENAI_API_KEY and SENDER_EMAIL and APP_PASSWORD):
    raise SystemExit("Missing OPENAI_API_KEY, SENDER_EMAIL or APP_PASSWORD in .env")

# modern OpenAI client (openai>=1.0.0)
from openai import OpenAI
client = OpenAI(api_key=OPENAI_API_KEY)


# Basic logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

# --- Template for the email body (use Jinja placeholders) ---
BODY_TEMPLATE = """Hi {{ name }},

I hope you’re doing well. I’m a final-year Computer Science student focusing on AI and ML,
and I’m very interested in internship opportunities at {{ company }}. I’ve worked on projects
involving LLM-driven agents and automated workflows (examples: autonomous outreach agent, financial advisor agent).
If you have 10–15 minutes, I’d love to briefly discuss possible internship roles and how I might contribute.

Thanks for your time,
{{ from_name }}
"""

# Optional subject template
SUBJECT_TEMPLATE = "AI/ML internship — quick chat about opportunities at {{ company }}"

# --- Tools / functions ---
def read_contacts(csv_path):
    contacts = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if not r.get("email"):
                continue
            contacts.append({
                "email": r.get("email").strip(),
                "name": r.get("name", "").strip() or r.get("first_name", "").strip(),
                "company": r.get("company", "").strip(),
                "raw": r
            })
    return contacts

def generate_personalized(contact, tone="polite", max_tokens=300):
    """
    Uses the modern OpenAI Python client to generate a short personalized email.
    Falls back to Jinja base template if the API call fails.
    """
    jinja_ctx = {
        "name": contact.get("name") or "there",
        "company": contact.get("company") or "",
        "from_name": FROM_NAME
    }
    # Starter body (Jinja)
    base_body = Template(BODY_TEMPLATE).render(**jinja_ctx)
    subject = Template(SUBJECT_TEMPLATE).render(**jinja_ctx)

    system_msg = (
        "You are a concise professional assistant that tailors outreach emails. "
        "Given recipient info and a base email, produce a polished, short (3-6 sentences) personalized email. "
        "Keep the same CTA asking for 10-15 minutes."
    )
    user_prompt = f"""
Recipient info:
Name: {jinja_ctx['name']}
Company: {jinja_ctx['company']}

Base email:
{base_body}

Tone: {tone}

Produce only the final email body (no commentary).
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.6,
            n=1,
        )
        # The new response structure: get the assistant content
        body = resp.choices[0].message["content"].strip()
        if not body:
            body = base_body
    except Exception as e:
        logging.warning(f"OpenAI call failed: {e}. Falling back to base template.")
        body = base_body

    return subject, body



from email.utils import make_msgid

def send_email(smtp_conn, to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = f"{FROM_NAME} <{SENDER_EMAIL}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain="yourdomain.com")
    msg.set_content(body)
    smtp_conn.send_message(msg)
    return msg["Message-ID"]


def init_smtp():
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.ehlo()
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    return server

def log_result(row, status, note=""):
    file_exists = os.path.isfile(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["email", "name", "company", "status", "timestamp", "note"])
        writer.writerow([row.get("email"), row.get("name"), row.get("company"), status, datetime.utcnow().isoformat(), note])

# --- Coordinator: main flow ---
def main(csv_path="contacts.csv", dry_run=True, tone="polite"):
    contacts = read_contacts(csv_path)
    if not contacts:
        logging.error("No contacts found. Check CSV.")
        return

    logging.info(f"Loaded {len(contacts)} contacts from {csv_path}")

    if dry_run:
        logging.info("DRY RUN mode: Emails will not be sent. Set dry_run=False to send.")

    # Initialize SMTP (only if not dry-run)
    smtp_conn = None
    if not dry_run:
        logging.info("Initializing SMTP connection...")
        smtp_conn = init_smtp()
        logging.info("SMTP connected.")

    try:
        for c in tqdm(contacts, desc="Processing contacts"):
            to = c["email"]
            # generate
            subject, body = generate_personalized(c, tone=tone)
            # quick local check for bad email
            if "@" not in to or to.count("@") != 1:
                logging.warning(f"Invalid email: {to}")
                log_result(c, "INVALID", "bad email format")
                continue

            # show preview in dry run
            logging.info(f"Prepared email -> TO: {to} SUBJECT: {subject}")
            if dry_run:
                logging.debug("Email body preview:\n" + body.replace("\n", " "))
                log_result(c, "PREPARED", "dry_run")
                time.sleep(0.5)
                continue

            # send
            try:
                send_email(smtp_conn, to, subject, body)
                logging.info(f"Sent to {to}")
                log_result(c, "SENT", "")
            except Exception as e:
                logging.error(f"Failed to send to {to}: {e}")
                log_result(c, "FAILED", str(e))

            # rate limit between sends
            time.sleep(RATE_LIMIT_SECONDS)

    finally:
        if smtp_conn:
            try:
                smtp_conn.quit()
            except Exception:
                pass

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Autonomous outreach agent (CSV -> personalized Gmail via SMTP)")
    parser.add_argument("--csv", default="contacts.csv", help="Path to contacts CSV")
    parser.add_argument("--send", action="store_true", help="Actually send emails (remove dry-run)")
    parser.add_argument("--tone", default="polite", help="Tone for personalization (polite/formal/friendly)")
    args = parser.parse_args()
    main(csv_path=args.csv, dry_run=not args.send, tone=args.tone)
