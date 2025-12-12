# 🚀 Autonomous Email Outreach Agent

A lightweight, single-user AI-powered agent that automates end-to-end recruiter outreach. It reads a CSV of contacts, generates personalized emails (LLM or template-based), sends them via Gmail SMTP, and logs all results for tracking.

This project focuses on practical agentic automation — no UI, no frameworks, just a clean workflow you can run locally.

---

## ✨ Features

### 1. CSV-Driven Outreach Workflow
- Accepts a simple CSV: `email, name, company`
- Validates entries and prepares them for sending
- Supports any number of contacts

### 2. AI-Backed Personalization (Optional)
- Uses OpenAI Chat Completion API to rewrite outreach emails
- Automatically falls back to template-based personalization if:
  - API quota is exceeded (429)
  - API key is missing or disabled
- Smooth hybrid behavior ensures reliability even without LLM access

### 3. Autonomous Email Sending via Gmail SMTP
- Uses Gmail App Password for secure SMTP authentication
- Sends each email with configurable rate-limiting (e.g., 10–30s per email)
- Prevents Gmail throttling and maintains deliverability

### 4. Failure-Aware Execution
Handles:
- Invalid email formats
- OpenAI quota errors
- SMTP send errors
- Continues the workflow gracefully

### 5. Structured Logging
Every run updates `outreach_log.csv` with:

| email | name | company | status | timestamp | note |
|-------|------|---------|--------|-----------|------|

Statuses include:
- `PREPARED` (dry run)
- `SENT`
- `FAILED`
- `INVALID`

Useful for analytics and reply-tracking pipeline extensions.

---

## 🧠 Why This Counts as an Agent

Even without a UI, this script is an autonomous, tool-using, multi-step agent:

1. Ingests data
2. Plans & generates personalized messages
3. Performs actions through external tools (SMTP)
4. Handles failures & fallback pathways
5. Logs state & outcomes

This is core agentic behavior — far beyond a simple script.

---

## 📁 Project Structure
```
autobot/
├── outreach.py         # Main agent script
├── contacts.csv        # Sample input contacts
├── outreach_log.csv    # Generated logs
├── .env                # Secrets (OpenAI key, Gmail app password)
└── README.md           # Project documentation
```

---

## 🔧 Setup Instructions

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd autobot
```

### 2. Create a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
```

### 3. Install dependencies
```bash
pip install openai python-dotenv jinja2 tqdm
```

### 4. Configure `.env`
```env
OPENAI_API_KEY=your-openai-key   # Optional; will fall back to templates if missing or quota exceeded
SENDER_EMAIL=yourgmail@gmail.com
APP_PASSWORD=your_app_password
FROM_NAME="Your Name"
RATE_LIMIT_SECONDS=15
LOG_FILE=outreach_log.csv
USE_OPENAI=true
```

### 5. Prepare your contact CSV
```csv
email,name,company
recruiter@example.com,Jane Doe,Acme Corp
...
```

---

## ▶️ Running the Agent

### Dry run (no emails sent)
Generates drafts and logs them as `PREPARED`:
```bash
python outreach.py --csv contacts.csv
```

### Actual sending
Sends email via Gmail SMTP:
```bash
python outreach.py --csv contacts.csv --send
```

### Optional: Custom tone
```bash
python outreach.py --csv contacts.csv --tone formal
```

---

## 📬 How It Works (Flow Overview)

1. Load `.env` → authenticate SMTP
2. Read `contacts.csv`
3. For each contact:
   - Generate email via OpenAI (if enabled & quota available)
   - Otherwise use Jinja template
   - Send message via Gmail SMTP
   - Log status to `outreach_log.csv`
4. Respect rate limits between sends
5. Close SMTP session

The entire workflow is autonomous after the user provides the CSV.

---

## 🛡 Security Notes

- Uses Gmail App Password (safer than real password)
- `.env` is excluded from Git
- Rate-limits sending to avoid account flags
- Does not store sensitive data outside local machine

---

## 🚀 Future Enhancements (Easy to Expand)

This project can grow into a full agentic system:

- IMAP-based reply detection
- LLM reply classification (positive/neutral/negative)
- Autonomous follow-up generation
- Multiple templates + A/B testing
- Web dashboard for monitoring
- Chrome automation to fetch recruiter data

---

## 📄 License

MIT License - feel free to use and modify for your own outreach needs.

---

## 🤝 Contributing

Pull requests welcome! Please open an issue first to discuss major changes.

---

## ⚠️ Disclaimer

Use responsibly. Ensure compliance with anti-spam laws (CAN-SPAM, GDPR) and recipient consent requirements in your jurisdiction.
