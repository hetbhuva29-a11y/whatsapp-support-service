# WhatsApp Support Microservice (FastAPI + SQLite)

A full-featured Python backend built for the **n8n WhatsApp Support Automation** workflow.

## Files
- `app.py` — FastAPI server with SQLite persistence, smart FAQ scoring, order tracking, SLA-backed escalation routing, customer profiles, and analytics.
- `data.py` — Seed data for orders (`ORD-1001`–`ORD-1004`), customers, FAQ knowledge base (`FAQ-01`–`FAQ-07`), agents, and SLA policies.
- `requirements.txt` — Python dependencies.
- `render.yaml` — Render deployment configuration.

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check + DB counts |
| `POST` | `/support/process` | Main endpoint called by n8n (`faq`, `order_status`, `escalation`, `other`) |
| `GET` | `/orders/{order_id}` | Full order breakdown, items, tracking URL & timeline |
| `GET` | `/faqs` | List FAQ knowledge base (optional `?category=Refunds`) |
| `GET` | `/customers/{sender}` | Customer tier, order history & ticket history |
| `GET` | `/tickets` | Filter escalation tickets (`?status=open&priority=high`) |
| `GET` | `/tickets/{ticket_id}` | Get one escalation ticket |
| `PATCH` | `/tickets/{ticket_id}` | Update ticket status (`open`, `in_progress`, `resolved`, `closed`) |
| `GET` | `/analytics` | Live counts by intent, priority, department & status |

## Run Locally
```powershell
cd D:\whatsapp-support-service
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```
Open http://localhost:8000/docs for the interactive Swagger UI.
