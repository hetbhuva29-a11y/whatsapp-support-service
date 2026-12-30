"""Seed data for orders, customers, FAQs, support agents, and SLA policies."""

CUSTOMERS = {
    "919876543210": {
        "sender": "919876543210",
        "name": "Het Bhuva",
        "email": "hetbhuva29@gmail.com",
        "tier": "Gold",
        "city": "Ahmedabad",
        "joined_at": "2024-03-15",
        "total_orders": 12,
        "lifetime_value_inr": 48500,
    },
    "919825012345": {
        "sender": "919825012345",
        "name": "Priya Patel",
        "email": "priya.patel@example.com",
        "tier": "Platinum",
        "city": "Surat",
        "joined_at": "2023-08-01",
        "total_orders": 27,
        "lifetime_value_inr": 112000,
    },
    "919909054321": {
        "sender": "919909054321",
        "name": "Rohan Shah",
        "email": "rohan.shah@example.com",
        "tier": "Standard",
        "city": "Vadodara",
        "joined_at": "2026-01-10",
        "total_orders": 3,
        "lifetime_value_inr": 6400,
    },
}

ORDERS = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "customer_sender": "919876543210",
        "status": "Shipped",
        "payment_status": "Paid (UPI)",
        "carrier": "BlueDart",
        "tracking_number": "BD784512963IN",
        "tracking_url": "https://www.bluedart.com/tracking?id=BD784512963IN",
        "placed_at": "2026-12-27T11:20:00Z",
        "eta": "2026-12-31",
        "total_inr": 4599,
        "return_eligible": False,
        "cancel_eligible": False,
        "items": [
            {"sku": "ELEC-201", "name": "Wireless Noise-Cancelling Earbuds", "qty": 1, "price_inr": 3999},
            {"sku": "ACC-014", "name": "USB-C Fast Charging Cable (2m)", "qty": 1, "price_inr": 600},
        ],
        "timeline": [
            {"time": "2026-12-27 16:50 IST", "event": "Order placed & payment confirmed"},
            {"time": "2026-12-28 09:15 IST", "event": "Packed at Ahmedabad fulfillment hub"},
            {"time": "2026-12-29 06:40 IST", "event": "Picked up by BlueDart courier"},
            {"time": "2026-12-30 08:10 IST", "event": "In transit — arrived at regional sort center"},
        ],
    },
    "ORD-1002": {
        "order_id": "ORD-1002",
        "customer_sender": "919825012345",
        "status": "Out for Delivery",
        "payment_status": "Paid (Card)",
        "carrier": "Delhivery",
        "tracking_number": "DL998811223IN",
        "tracking_url": "https://www.delhivery.com/track/package/DL998811223IN",
        "placed_at": "2026-12-26T08:05:00Z",
        "eta": "Today by 6:00 PM IST",
        "total_inr": 2499,
        "return_eligible": False,
        "cancel_eligible": False,
        "items": [
            {"sku": "HOME-108", "name": "Smart LED Desk Lamp", "qty": 1, "price_inr": 2499},
        ],
        "timeline": [
            {"time": "2026-12-26 13:35 IST", "event": "Order placed & payment confirmed"},
            {"time": "2026-12-27 10:00 IST", "event": "Dispatched from warehouse"},
            {"time": "2026-12-30 07:30 IST", "event": "Out for delivery with local courier"},
        ],
    },
    "ORD-1003": {
        "order_id": "ORD-1003",
        "customer_sender": "919909054321",
        "status": "Processing",
        "payment_status": "Pending (COD)",
        "carrier": "Pending pickup",
        "tracking_number": None,
        "tracking_url": None,
        "placed_at": "2026-12-30T04:15:00Z",
        "eta": "2027-01-03",
        "total_inr": 1850,
        "return_eligible": False,
        "cancel_eligible": True,
        "items": [
            {"sku": "APP-042", "name": "Cotton Hoodie (Size L)", "qty": 1, "price_inr": 1850},
        ],
        "timeline": [
            {"time": "2026-12-30 09:45 IST", "event": "Order received — awaiting warehouse packing"},
        ],
    },
    "ORD-1004": {
        "order_id": "ORD-1004",
        "customer_sender": "919876543210",
        "status": "Delivered",
        "payment_status": "Paid (UPI)",
        "carrier": "BlueDart",
        "tracking_number": "BD445566778IN",
        "tracking_url": "https://www.bluedart.com/tracking?id=BD445566778IN",
        "placed_at": "2026-12-18T10:00:00Z",
        "eta": "Delivered on 2026-12-22",
        "total_inr": 6299,
        "return_eligible": True,
        "cancel_eligible": False,
        "items": [
            {"sku": "TECH-310", "name": "Mechanical Keyboard (Brown Switches)", "qty": 1, "price_inr": 6299},
        ],
        "timeline": [
            {"time": "2026-12-18 15:30 IST", "event": "Order placed & payment confirmed"},
            {"time": "2026-12-19 11:00 IST", "event": "Shipped via BlueDart"},
            {"time": "2026-12-22 14:20 IST", "event": "Delivered & signed by recipient"},
        ],
    },
}

FAQ_KB = [
    {
        "id": "FAQ-01",
        "category": "Refunds",
        "keywords": ["refund", "money back", "reimburse", "charged twice", "payment failed"],
        "question": "How long do refunds take?",
        "answer": (
            "Refunds are initiated within 24 hours of return inspection and reflect in your "
            "original payment method within 5–7 business days (2–3 days for UPI)."
        ),
        "link": "https://example.com/help/refunds",
    },
    {
        "id": "FAQ-02",
        "category": "Returns",
        "keywords": ["return", "replace", "exchange", "wrong item", "size issue"],
        "question": "What is your return & exchange policy?",
        "answer": (
            "Eligible items can be returned or exchanged within 14 days of delivery in original "
            "packaging. Share your Order ID (e.g. ORD-1004) to start a free pickup."
        ),
        "link": "https://example.com/help/returns",
    },
    {
        "id": "FAQ-03",
        "category": "Shipping",
        "keywords": ["shipping", "delivery", "deliver", "how long", "express", "free shipping", "cod"],
        "question": "How long does shipping take?",
        "answer": (
            "Standard delivery takes 3–5 business days (free above ₹999). Express delivery "
            "takes 1–2 business days in metro cities. Cash on Delivery (COD) is available up to ₹10,000."
        ),
        "link": "https://example.com/help/shipping",
    },
    {
        "id": "FAQ-04",
        "category": "Support Hours",
        "keywords": ["hours", "timing", "open", "contact", "phone", "call", "available", "office"],
        "question": "When is customer support available?",
        "answer": (
            "Our live support team is available Monday to Saturday, 9:00 AM to 7:00 PM IST. "
            "Automated order tracking and FAQs run 24/7 right here on WhatsApp."
        ),
        "link": "https://example.com/help/contact",
    },
    {
        "id": "FAQ-05",
        "category": "Cancellation",
        "keywords": ["cancel", "cancellation", "stop order", "change address"],
        "question": "Can I cancel or modify my order?",
        "answer": (
            "Orders in 'Processing' status can be cancelled immediately with a full refund. "
            "Once shipped, please refuse delivery at the doorstep or initiate a return after receipt."
        ),
        "link": "https://example.com/help/cancellations",
    },
    {
        "id": "FAQ-06",
        "category": "Warranty",
        "keywords": ["warranty", "guarantee", "repair", "broken", "defect", "service center"],
        "question": "Do electronics come with a warranty?",
        "answer": (
            "All electronics include a 1-year manufacturer warranty covering hardware defects. "
            "Keep your digital invoice and Order ID ready when raising a warranty claim."
        ),
        "link": "https://example.com/help/warranty",
    },
    {
        "id": "FAQ-07",
        "category": "Invoice & GST",
        "keywords": ["invoice", "bill", "receipt", "gst", "tax", "download"],
        "question": "How do I get my GST invoice?",
        "answer": (
            "A GST-compliant PDF invoice is automatically emailed once your order ships. "
            "Share your Order ID if you'd like us to resend a copy."
        ),
        "link": "https://example.com/help/invoices",
    },
]

AGENTS = [
    {"id": "AGT-01", "name": "Aarav Mehta", "department": "billing", "shift": "IST-Day"},
    {"id": "AGT-02", "name": "Sneha Nair", "department": "logistics", "shift": "IST-Day"},
    {"id": "AGT-03", "name": "Vikram Joshi", "department": "quality", "shift": "IST-Day"},
    {"id": "AGT-04", "name": "Neha Verma", "department": "general", "shift": "IST-Day"},
]

SLA_POLICY = {
    "critical": {"response_minutes": 15, "resolution_hours": 4},
    "high": {"response_minutes": 30, "resolution_hours": 8},
    "normal": {"response_minutes": 120, "resolution_hours": 24},
    "low": {"response_minutes": 240, "resolution_hours": 48},
}
