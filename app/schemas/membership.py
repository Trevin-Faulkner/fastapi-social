from typing import Optional

from pydantic import BaseModel

from app.models.user import MembershipPlan


class Plan(BaseModel):
    code: MembershipPlan
    name: str
    price_monthly: float
    connection_limit: Optional[int]
    perks: list[str]


class PaypalOrderRequest(BaseModel):
    plan: MembershipPlan
    success_url: str
    cancel_url: str


class PaypalOrderResponse(BaseModel):
    order_id: str
    approve_url: str
