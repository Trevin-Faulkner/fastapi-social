from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db.session import get_db
from app.models.user import MembershipPlan, User
from app.schemas.membership import PaypalOrderRequest, PaypalOrderResponse, Plan
from app.services.payments import PLAN_DEFINITIONS, create_paypal_order

router = APIRouter()


@router.get("/plans", response_model=List[Plan])
async def list_plans():
    return list(PLAN_DEFINITIONS.values())


@router.post("/checkout", response_model=PaypalOrderResponse)
async def create_checkout(
    payload: PaypalOrderRequest,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if payload.plan == MembershipPlan.free:
        current_user.membership = MembershipPlan.free
        await db.commit()
        return PaypalOrderResponse(order_id="free", approve_url="")

    order = await create_paypal_order(payload.plan, payload.success_url, payload.cancel_url)
    approve = next((link["href"] for link in order.get("links", []) if link.get("rel") == "approve"), None)
    return PaypalOrderResponse(order_id=order["id"], approve_url=approve or "")


@router.post("/apply/{plan}", response_model=Plan)
async def apply_plan(
    plan: MembershipPlan,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if plan not in PLAN_DEFINITIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    current_user.membership = plan
    await db.commit()
    return PLAN_DEFINITIONS[plan]
