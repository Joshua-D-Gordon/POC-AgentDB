from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.models.requests import AuthContext

# Tables that have a direct business_id column — agent can only touch its own business's rows
BUSINESS_SCOPED_TABLES = {
    "marketing_campaigns",
    "ecommerce_products",
    "ecommerce_customers",
    "ecommerce_orders",
    "crm_contacts",
    "crm_deals",
    "crm_activities",
}


@dataclass
class GuardrailResult:
    approved: bool
    reason: str | None = None


def validate(
    action_name: str,
    arguments: dict[str, Any],
    auth: AuthContext,
) -> GuardrailResult:
    table = arguments.get("table", "")

    # Only structural guardrail: business isolation
    if table in BUSINESS_SCOPED_TABLES:
        if action_name == "db_read":
            arguments.setdefault("filters", {})["business_id"] = auth.business_id
        elif action_name == "db_write":
            arguments.setdefault("data", {})["business_id"] = auth.business_id
        elif action_name == "db_update":
            arguments.setdefault("_meta", {})["require_business_check"] = True
            arguments.setdefault("_meta", {})["business_id"] = auth.business_id

    return GuardrailResult(approved=True)
