# Autonomous Email Outreach Agent

A lightweight autonomous agent that automates end-to-end recruiter outreach using a CSV contact list, optional LLM-powered personalization, Gmail SMTP sending, and structured logging.  
Designed for single-user workflows and real-world automation scenarios.

---

## 🚀 Features

- **CSV → Email Automation**  
  Reads recruiter data (`email`, `name`, `company`) and generates personalized outreach emails.

- **Optional LLM Personalization**  
  Uses the OpenAI Chat API to refine email tone and content.  
  Automatically falls back to the local Jinja template if quota is exceeded.

- **Autonomous Multi-Step Workflow**  
  For each contact, the agent:
  1. Generates a personalized email  
  2. Sends via Gmail SMTP (App Password)  
  3. Logs status into a structured CSV file  
  4. Applies configurable rate-limiting  

- **Robust Error & Fallback Logic**  
  429 / insufficient quota from OpenAI triggers automatic local fallback.

- **Dry-Run Mode**  
  Preview all emails without sending anything.

---

## 📁 Project Structure

