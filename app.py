"""
WhatsApp Support Backend Microservice (FastAPI + SQLite)
Designed to be called by n8n's WhatsApp Support Automation workflow.

Features:
- Intent-specific processing: FAQ matching, Order tracking/eligibility, Escalations, General
- Persistent SQLite ticket & interaction logging
- Automatic priority, SLA, department routing, and support agent assignment
- Customer profile & order history lookup
- Live support analytics endpoint
- Built-in Swagger UI at /docs
"""

from datetime import datetime, timedelta, timezone
import logging
import os
import re
import sqlite3
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from data import AGENTS, CUSTOMERS, FAQ_KB, ORDERS, SLA_POLICY

# ---------------------------------------------------------------------------
# Logging & App Setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("whatsapp-support")

DB_PATH = os.environ.get("SUPPORT_DB_PATH", os.path.join(os.path.dirname(__file__), "support.db"))

app = FastAPI(
    title="WhatsApp Support Microservice",
    description=(
        "Full-featured FastAPI backend for n8n WhatsApp Support Automation: "
        "smart FAQ scoring, order tracking & eligibility, SLA-backed ticket escalations, "
        "SQLite persistence, customer profiles, and analytics."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Database Initialization (SQLite)
# ---------------------------------------------------------------------------
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                sender TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                intent TEXT NOT NULL,
                priority TEXT NOT NULL,
                department TEXT NOT NULL,
                assigned_agent TEXT NOT NULL,
                status TEXT NOT NULL,
                order_id TEXT,
                message TEXT NOT NULL,
                reply TEXT NOT NULL,
                sla_response_due TEXT NOT NULL,
                sla_resolution_due TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                intent TEXT NOT NULL,
                order_id TEXT,
                faq_id TEXT,
                message TEXT NOT NULL,
                reply TEXT NOT NULL,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class SupportRequest(BaseModel):
    intent: str = Field(..., description="Intent label: faq, order_status, escalation, or other")
    message: str = Field(..., description="Raw customer WhatsApp message")
    sender: str = Field(..., description="Customer phone number / WhatsApp ID")
    name: Optional[str] = Field(default="Customer", description="Customer display name")
    order_id: Optional[str] = Field(default=None, description="Optional extracted Order ID (e.g. ORD-1001)")


class TicketStatusUpdate(BaseModel):
    status: str = Field(..., description="New status: open, in_progress, resolved, or closed")


class SupportResponse(BaseModel):
    ok: bool = True
    intent: str
    status: str
    ticket_priority: str
    reply: str
    processed_at: str
    ticket_id: Optional[str] = None
    department: Optional[str] = None
    assigned_agent: Optional[str] = None
    sla_response_due: Optional[str] = None
    sla_resolution_due: Optional[str] = None
    customer_tier: Optional[str] = None
    faq_match: Optional[dict[str, Any]] = None
    order_details: Optional[dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Helper Business Logic
# ---------------------------------------------------------------------------
def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def extract_order_id(message: str, explicit_order_id: Optional[str]) -> Optional[str]:
    if explicit_order_id and explicit_order_id.strip():
        return explicit_order_id.strip().upper()
    match = re.search(r"ORD-\d+", message or "", re.IGNORECASE)
    return match.group(0).upper() if match else None


def get_customer_profile(sender: str, fallback_name: str) -> dict[str, Any]:
    return CUSTOMERS.get(
        sender,
        {
            "sender": sender,
            "name": fallback_name or "Customer",
            "email": None,
            "tier": "Standard",
            "city": "Unknown",
            "total_orders": 0,
            "lifetime_value_inr": 0,
        },
    )


def match_best_faq(message: str) -> tuple[Optional[dict[str, Any]], float]:
    """Score FAQ entries by keyword hits and token overlap."""
    msg_lower = message.lower()
    msg_tokens = set(re.findall(r"[a-z0-9]+", msg_lower))
    best_entry = None
    best_score = 0.0

    for entry in FAQ_KB:
        score = 0.0
        for kw in entry["keywords"]:
            if kw in msg_lower:
                score += 2.0
        q_tokens = set(re.findall(r"[a-z0-9]+", entry["question"].lower()))
        overlap = len(msg_tokens.intersection(q_tokens))
        score += overlap * 0.4
        if score > best_score:
            best_score = score
            best_entry = entry

    confidence = round(min(best_score / 4.0, 0.99), 2)
    return (best_entry, confidence) if best_score >= 1.2 else (None, 0.0)


def detect_escalation_severity(message: str, tier: str) -> tuple[str, str]:
    """Determine (priority, department) for escalation requests."""
    msg = message.lower()

    # Department routing
    if any(w in msg for w in ["charged", "double", "payment", "refund", "invoice", "fraud", "scam"]):
        department = "billing"
    elif any(w in msg for w in ["damaged", "broken", "defective", "missing", "wrong item"]):
        department = "quality"
    elif any(w in msg for w in ["late", "lost", "courier", "delayed", "delivery", "shipping"]):
        department = "logistics"
    else:
        department = "general"

    # Priority calculation
    critical_words = ["fraud", "scam", "lawyer", "legal", "police", "urgent", "emergency", "stolen"]
    high_words = ["angry", "worst", "terrible", "damaged", "broken", "refund", "manager", "human", "complaint"]
    if any(w in msg for w in critical_words):
        priority = "critical"
    elif any(w in msg for w in high_words) or tier in ("Gold", "Platinum"):
        priority = "high"
    else:
        priority = "normal"

    return priority, department


def pick_agent(department: str) -> str:
    for agent in AGENTS:
        if agent["department"] == department:
            return f"{agent['name']} ({agent['id']})"
    return f"{AGENTS[-1]['name']} ({AGENTS[-1]['id']})"


def log_interaction(
    sender: str,
    name: str,
    intent: str,
    order_id: Optional[str],
    faq_id: Optional[str],
    message: str,
    reply: str,
    status: str,
    priority: str,
    created_at: str,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO interactions
            (sender, customer_name, intent, order_id, faq_id, message, reply, status, priority, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (sender, name, intent, order_id, faq_id, message, reply, status, priority, created_at),
        )
        conn.commit()


def create_ticket(
    sender: str,
    name: str,
    intent: str,
    priority: str,
    department: str,
    assigned_agent: str,
    status: str,
    order_id: Optional[str],
    message: str,
    reply: str,
    now_dt: datetime,
) -> tuple[str, str, str]:
    sla = SLA_POLICY.get(priority, SLA_POLICY["normal"])
    response_due = (now_dt + timedelta(minutes=sla["response_minutes"])).isoformat()
    resolution_due = (now_dt + timedelta(hours=sla["resolution_hours"])).isoformat()
    ticket_id = f"ESC-{int(now_dt.timestamp())}"

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO tickets
            (ticket_id, sender, customer_name, intent, priority, department, assigned_agent,
             status, order_id, message, reply, sla_response_due, sla_resolution_due, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                sender,
                name,
                intent,
                priority,
                department,
                assigned_agent,
                status,
                order_id,
                message,
                reply,
                response_due,
                resolution_due,
                now_dt.isoformat(),
            ),
        )
        conn.commit()

    return ticket_id, response_due, resolution_due


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "service": "WhatsApp Support Microservice",
        "version": "2.0.0",
        "docs": "/docs",
        "endpoints": [
            "GET /health",
            "POST /support/process",
            "GET /orders/{order_id}",
            "GET /faqs",
            "GET /customers/{sender}",
            "GET /tickets",
            "GET /tickets/{ticket_id}",
            "PATCH /tickets/{ticket_id}",
            "GET /analytics",
        ],
    }


@app.get("/health")
def health():
    with get_conn() as conn:
        ticket_count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        interaction_count = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
    return {
        "status": "ok",
        "timestamp": utc_now().isoformat(),
        "database": "sqlite",
        "total_tickets": ticket_count,
        "total_interactions": interaction_count,
    }


@app.post("/support/process", response_model=SupportResponse)
def process_support(req: SupportRequest):
    now_dt = utc_now()
    now_iso = now_dt.isoformat()
    intent = req.intent.strip().lower()
    customer = get_customer_profile(req.sender, req.name or "Customer")
    display_name = req.name if req.name and req.name != "Customer" else customer["name"]
    order_key = extract_order_id(req.message, req.order_id)

    logger.info("Processing intent=%s sender=%s order_id=%s", intent, req.sender, order_key)

    # --- 1. ORDER STATUS ---
    if intent == "order_status":
        if order_key and order_key in ORDERS:
            order = ORDERS[order_key]
            items_summary = ", ".join(f"{item['name']} x{item['qty']}" for item in order["items"])
            eligibility = []
            if order["cancel_eligible"]:
                eligibility.append("Eligible for cancellation")
            if order["return_eligible"]:
                eligibility.append("Eligible for 14-day return")
            eligibility_line = f"\nNote: {' | '.join(eligibility)}." if eligibility else ""
            track_line = f"\nTrack: {order['tracking_url']}" if order["tracking_url"] else ""

            reply = (
                f"Hi {display_name}, your order *{order_key}* ({items_summary}) is currently "
                f"*{order['status']}*.\n"
                f"Carrier: {order['carrier']} | ETA: {order['eta']} | Total: ₹{order['total_inr']}"
                f"{track_line}{eligibility_line}"
            )
            log_interaction(req.sender, display_name, intent, order_key, None, req.message, reply, order["status"], "normal", now_iso)
            return SupportResponse(
                intent=intent,
                status=order["status"],
                ticket_priority="normal",
                reply=reply,
                processed_at=now_iso,
                customer_tier=customer["tier"],
                order_details=order,
            )

        known_ids = ", ".join(sorted(ORDERS.keys()))
        reply = (
            f"Hi {display_name}, we couldn't locate order '{order_key or 'N/A'}'. "
            f"Please reply with a valid Order ID (demo IDs: {known_ids})."
        )
        log_interaction(req.sender, display_name, intent, order_key, None, req.message, reply, "not_found", "normal", now_iso)
        return SupportResponse(
            intent=intent,
            status="not_found",
            ticket_priority="normal",
            reply=reply,
            processed_at=now_iso,
            customer_tier=customer["tier"],
        )

    # --- 2. FAQ ---
    if intent == "faq":
        faq_entry, confidence = match_best_faq(req.message)
        if faq_entry:
            reply = (
                f"Hi {display_name}, {faq_entry['answer']}\n"
                f"More details: {faq_entry['link']}"
            )
            faq_meta = {
                "id": faq_entry["id"],
                "category": faq_entry["category"],
                "question": faq_entry["question"],
                "confidence": confidence,
                "link": faq_entry["link"],
            }
            status = "answered"
        else:
            reply = (
                f"Hi {display_name}, thanks for asking! Our team can help with refunds, returns, "
                "shipping, cancellations, warranties, GST invoices, and support hours. "
                "Reply with a bit more detail and we'll assist right away."
            )
            faq_meta = None
            status = "fallback_answered"

        log_interaction(
            req.sender,
            display_name,
            intent,
            order_key,
            faq_entry["id"] if faq_entry else None,
            req.message,
            reply,
            status,
            "low",
            now_iso,
        )
        return SupportResponse(
            intent=intent,
            status=status,
            ticket_priority="low",
            reply=reply,
            processed_at=now_iso,
            customer_tier=customer["tier"],
            faq_match=faq_meta,
        )

    # --- 3. ESCALATION ---
    if intent == "escalation":
        priority, department = detect_escalation_severity(req.message, customer["tier"])
        assigned_agent = pick_agent(department)
        sla = SLA_POLICY[priority]

        reply = (
            f"Hi {display_name}, we've escalated your request to our *{department.title()}* team "
            f"(Priority: *{priority.upper()}*).\n"
            f"Assigned Agent: {assigned_agent}\n"
            f"Expected first response within *{sla['response_minutes']} minutes*."
        )
        ticket_id, response_due, resolution_due = create_ticket(
            sender=req.sender,
            name=display_name,
            intent=intent,
            priority=priority,
            department=department,
            assigned_agent=assigned_agent,
            status="open",
            order_id=order_key,
            message=req.message,
            reply=reply,
            now_dt=now_dt,
        )
        reply = f"Ticket *{ticket_id}* created.\n" + reply
        log_interaction(req.sender, display_name, intent, order_key, None, req.message, reply, "escalated", priority, now_iso)

        return SupportResponse(
            intent=intent,
            status="escalated",
            ticket_priority=priority,
            reply=reply,
            processed_at=now_iso,
            ticket_id=ticket_id,
            department=department,
            assigned_agent=assigned_agent,
            sla_response_due=response_due,
            sla_resolution_due=resolution_due,
            customer_tier=customer["tier"],
        )

    # --- 4. OTHER / GENERAL ---
    reply = (
        f"Hi {display_name}, thanks for messaging us! We've logged your inquiry and a support "
        "specialist will follow up shortly. For quick tracking, send your Order ID (e.g. ORD-1001)."
    )
    log_interaction(req.sender, display_name, "other", order_key, None, req.message, reply, "received", "normal", now_iso)
    return SupportResponse(
        intent="other",
        status="received",
        ticket_priority="normal",
        reply=reply,
        processed_at=now_iso,
        customer_tier=customer["tier"],
    )


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    key = order_id.strip().upper()
    if key not in ORDERS:
        raise HTTPException(status_code=404, detail=f"Order '{key}' not found")
    return ORDERS[key]


@app.get("/faqs")
def list_faqs(category: Optional[str] = Query(default=None)):
    if category:
        return [f for f in FAQ_KB if f["category"].lower() == category.lower()]
    return FAQ_KB


@app.get("/customers/{sender}")
def get_customer(sender: str):
    profile = get_customer_profile(sender, "Customer")
    customer_orders = [o for o in ORDERS.values() if o["customer_sender"] == sender]
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM tickets WHERE sender = ? ORDER BY created_at DESC",
            (sender,),
        ).fetchall()
    return {
        "profile": profile,
        "orders": customer_orders,
        "tickets": [dict(r) for r in rows],
    }


@app.get("/tickets")
def list_tickets(
    status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    query = "SELECT * FROM tickets WHERE 1=1"
    params: list[Any] = []
    if status:
        query += " AND status = ?"
        params.append(status.lower())
    if priority:
        query += " AND priority = ?"
        params.append(priority.lower())
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return {"count": len(rows), "tickets": [dict(r) for r in rows]}


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found")
    return dict(row)


@app.patch("/tickets/{ticket_id}")
def update_ticket_status(ticket_id: str, payload: TicketStatusUpdate):
    allowed = {"open", "in_progress", "resolved", "closed"}
    new_status = payload.status.strip().lower()
    if new_status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(allowed)}")

    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE tickets SET status = ? WHERE ticket_id = ?",
            (new_status, ticket_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found")
        row = conn.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
    return dict(row)


@app.get("/analytics")
def get_analytics():
    with get_conn() as conn:
        total_interactions = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
        by_intent = dict(
            conn.execute("SELECT intent, COUNT(*) FROM interactions GROUP BY intent").fetchall()
        )
        total_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        by_priority = dict(
            conn.execute("SELECT priority, COUNT(*) FROM tickets GROUP BY priority").fetchall()
        )
        by_department = dict(
            conn.execute("SELECT department, COUNT(*) FROM tickets GROUP BY department").fetchall()
        )
        by_status = dict(
            conn.execute("SELECT status, COUNT(*) FROM tickets GROUP BY status").fetchall()
        )

    return {
        "generated_at": utc_now().isoformat(),
        "total_interactions": total_interactions,
        "interactions_by_intent": by_intent,
        "total_escalation_tickets": total_tickets,
        "tickets_by_priority": by_priority,
        "tickets_by_department": by_department,
        "tickets_by_status": by_status,
    }
