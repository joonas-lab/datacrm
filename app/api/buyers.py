"""
DataCRM — Public Buyers API
Hankintayksiköt: profiilit, ostokategoriat, top-toimittajat
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.database import (
    PublicBuyer, ProcurementNotice, BuyerSpendingCategory,
    BuyerTopSupplier, FrameworkAgreement
)
from app.models.schemas import (
    PublicBuyerBrief, PublicBuyerFull,
    ProcurementNoticeBrief, PaginatedResponse
)

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
async def list_buyers(
    q: Optional[str] = Query(None, description="Hae nimellä"),
    buyer_type: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("procurement_budget", description="name, procurement_budget, population"),
    sort_dir: Optional[str] = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Listaa hankintayksiköt suodattimineen."""
    query = select(PublicBuyer)
    count_query = select(func.count(PublicBuyer.id))

    if q:
        f = PublicBuyer.name.ilike(f"%{q}%")
        query = query.where(f)
        count_query = count_query.where(f)
    if buyer_type:
        query = query.where(PublicBuyer.buyer_type == buyer_type)
        count_query = count_query.where(PublicBuyer.buyer_type == buyer_type)
    if region:
        query = query.where(PublicBuyer.region.ilike(f"%{region}%"))
        count_query = count_query.where(PublicBuyer.region.ilike(f"%{region}%"))

    sort_col = {
        "name": PublicBuyer.name,
        "procurement_budget": PublicBuyer.procurement_budget,
        "population": PublicBuyer.population,
    }.get(sort_by, PublicBuyer.procurement_budget)

    query = query.order_by(desc(sort_col) if sort_dir == "desc" else sort_col)

    total = (await db.execute(count_query)).scalar() or 0
    pages = max(1, (total + page_size - 1) // page_size)

    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    buyers = result.scalars().all()

    return PaginatedResponse(
        items=[PublicBuyerBrief.model_validate(b) for b in buyers],
        total=total, page=page, page_size=page_size, pages=pages,
    )


@router.get("/{buyer_id}", response_model=PublicBuyerFull)
async def get_buyer(
    buyer_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae hankintayksikön täysi profiili."""
    result = await db.execute(
        select(PublicBuyer)
        .options(
            selectinload(PublicBuyer.spending_categories),
            selectinload(PublicBuyer.top_suppliers),
        )
        .where(PublicBuyer.id == buyer_id)
    )
    buyer = result.scalar_one_or_none()
    if not buyer:
        raise HTTPException(status_code=404, detail="Hankintayksikköä ei löydy")

    # Fetch recent notices
    notices_result = await db.execute(
        select(ProcurementNotice)
        .where(ProcurementNotice.buyer_id == buyer_id)
        .order_by(desc(ProcurementNotice.publish_date))
        .limit(20)
    )
    notices = notices_result.scalars().all()

    data = PublicBuyerFull.model_validate(buyer)
    data.recent_notices = [ProcurementNoticeBrief.model_validate(n) for n in notices]
    return data


@router.get("/{buyer_id}/notices", response_model=list[ProcurementNoticeBrief])
async def get_buyer_notices(
    buyer_id: UUID,
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Hae hankintayksikön ilmoitukset."""
    query = (
        select(ProcurementNotice)
        .where(ProcurementNotice.buyer_id == buyer_id)
    )
    if status:
        query = query.where(ProcurementNotice.status == status)
    
    query = query.order_by(desc(ProcurementNotice.publish_date)).limit(limit)
    result = await db.execute(query)
    return [ProcurementNoticeBrief.model_validate(n) for n in result.scalars().all()]


@router.get("/{buyer_id}/frameworks", response_model=list)
async def get_buyer_frameworks(
    buyer_id: UUID,
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """Hae hankintayksikön puitesopimukset."""
    query = select(FrameworkAgreement).where(FrameworkAgreement.buyer_id == buyer_id)
    if active_only:
        query = query.where(FrameworkAgreement.end_date >= func.current_date())
    
    query = query.order_by(FrameworkAgreement.end_date.asc())
    result = await db.execute(query)
    
    return [
        {
            "id": str(fa.id),
            "title": fa.title,
            "cpv_category": fa.cpv_category,
            "start_date": fa.start_date,
            "end_date": fa.end_date,
            "max_value": fa.max_value,
            "suppliers": fa.suppliers,
        }
        for fa in result.scalars().all()
    ]
