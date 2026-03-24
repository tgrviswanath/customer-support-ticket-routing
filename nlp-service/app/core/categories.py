"""
Ticket categories and their routing departments.
Used both during training (label mapping) and inference (routing logic).
"""

CATEGORIES = [
    "billing",
    "technical",
    "account",
    "shipping",
    "returns",
]

ROUTING = {
    "billing":   {"department": "Finance Team",        "priority": "high",   "sla_hours": 4},
    "technical": {"department": "Tech Support Team",   "priority": "high",   "sla_hours": 2},
    "account":   {"department": "Account Management",  "priority": "medium", "sla_hours": 8},
    "shipping":  {"department": "Logistics Team",      "priority": "medium", "sla_hours": 6},
    "returns":   {"department": "Returns & Refunds",   "priority": "low",    "sla_hours": 24},
}
