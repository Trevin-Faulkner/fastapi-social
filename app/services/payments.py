from typing import Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.models.user import MembershipPlan
from app.schemas.membership import Plan

settings = get_settings()

PLAN_DEFINITIONS = {
    MembershipPlan.free: Plan(
        code=MembershipPlan.free,
        name="Free",
        price_monthly=0.0,
        connection_limit=MembershipPlan.free.daily_limit,
        perks=["2 new connections per day", "Basic profile", "Real-time messaging"],
    ),
    MembershipPlan.plus: Plan(
        code=MembershipPlan.plus,
        name="Plus",
        price_monthly=19.0,
        connection_limit=MembershipPlan.plus.daily_limit,
        perks=["5 new connections per day", "Enhanced profile", "Priority support", "Advanced analytics"],
    ),
    MembershipPlan.pro: Plan(
        code=MembershipPlan.pro,
        name="Pro",
        price_monthly=49.0,
        connection_limit=None,
        perks=["Unlimited connections", "Premium badge", "24/7 priority support", "Advanced features"],
    ),
}


async def _paypal_headers() -> dict:
    if not settings.paypal_client_id or not settings.paypal_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="PayPal is not configured for this environment"
        )

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.paypal_base_url}/v1/oauth2/token",
            data={"grant_type": "client_credentials"},
            auth=(settings.paypal_client_id, settings.paypal_client_secret),
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Failed to authenticate with PayPal")
        token = resp.json().get("access_token")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


async def create_paypal_order(plan: MembershipPlan, success_url: str, cancel_url: str) -> dict:
    headers = await _paypal_headers()
    body = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": "USD",
                    "value": str(PLAN_DEFINITIONS[plan].price_monthly),
                }
            }
        ],
        "application_context": {"return_url": success_url, "cancel_url": cancel_url},
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{settings.paypal_base_url}/v2/checkout/orders", json=body, headers=headers)
        if resp.status_code >= 400:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="PayPal order creation failed")
        return resp.json()
