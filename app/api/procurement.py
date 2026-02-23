"""
DataCRM — Procurement Notices API
Hankintailmoitukset: HILMA & TED
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.database import (
    ProcurementNotice, ProcurementLot, ContractAward, Company
)
from app.models.schemas import (
    ProcurementNoticeBrief, ProcurementNoticeFull,
    ContractAwardOut, PaginatedResponse
)

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
async def list_notices(
    q: Optional[str] = Query(None, description="Tekstihaku otsikosta ja kuvauksesta"),
    status: Optional[str] = Query(None, description="OPEN, CLOSING, CLOSED, AWARDED, CANCELLED"),
    buyer_type: Optional[str] = Query(None, description="KUNTA, VALTIO, HYVINVOINTIALUE, YHTEISHANKINTAYKSIKKO"),
    cpv_main: Optional[str] = Query(None, description="CPV-pääkoodi (esim. 72000000)"),
    cpv_category: Optional[str] = Query(None, description="CPV-kategoria (esim. IT, Rakentaminen)"),
    region: Optional[str] = Query(None),
    threshold_type: Optional[str] = Query(None, description="EU, NATIONAL, SMALL"),
    min_value: Optional[int] = Query(None, description="Minimi ennakoitu arvo (sentit)"),
    max_value: Optional[int] = Query(None, description="Maksimi ennakoitu arvo"),
    sort_by: Optional[str] = Query("publish_date", description="publish_date, deadline, estimated_value"),
    sort_dir: Optional[str] = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    Hae ja suodata hankintailmoituksia.
    Tukee tekstihakua, CPV-suodatusta, alue- ja arvosuodattimia.
    """
    query = select(ProcurementNotice)
    count_query = select(func.count(ProcurementNotice.id))

    filters = []

    if q:
        q_filter = or_(
            ProcurementNotice.title.ilike(f"%{q}%"),
            ProcurementNotice.buyer_name.ilike(f"%{q}%"),
            ProcurementNotice.description.ilike(f"%{q}%"),
        )
        filters.append(q_filter)

    if status:
        filters.append(ProcurementNotice.status == status)
    if buyer_type:
        filters.append(ProcurementNotice.buyer_type == buyer_type)
    if cpv_main:
        filters.append(ProcurementNotice.cpv_main.like(f"{cpv_main}%"))
    if cpv_category:
        filters.append(ProcurementNotice.cpv_category == cpv_category)
    if region:
        filters.append(ProcurementNotice.region.ilike(f"%{region}%"))
    if threshold_type:
        filters.append(ProcurementNotice.threshold_type == threshold_type)
    if min_value:
        filters.append(ProcurementNotice.estimated_value >= min_value)
    if max_value:
        filters.append(ProcurementNotice.estimated_value <= max_value)

    if filters:
        combined = and_(*filters)
        query = query.where(combined)
        count_query = count_query.where(combined)

    # Sorting
    sort_col = {
        "publish_date": ProcurementNotice.publish_date,
        "deadline": ProcurementNotice.deadline,
        "estimated_value": ProcurementNotice.estimated_value,
        "title": ProcurementNotice.title,
    }.get(sort_by, ProcurementNotice.publish_date)

    query = query.order_by(desc(sort_col) if sort_dir == "desc" else sort_col)

    total = (await db.execute(count_query)).scalar() or 0
    pages = max(1, (total + page_size - 1) // page_size)

    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    notices = result.scalars().all()

    return PaginatedResponse(
        items=[ProcurementNoticeBrief.model_validate(n) for n in notices],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/open", response_model=list[ProcurementNoticeBrief])
async def list_open_notices(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Listaa avoimet hankintailmoitukset, deadline-järjestyksessä."""
    result = await db.execute(
        select(ProcurementNotice)
        .where(ProcurementNotice.status.in_(["OPEN", "CLOSING"]))
        .order_by(ProcurementNotice.deadline.asc())
        .limit(limit)
    )
    return [ProcurementNoticeBrief.model_validate(n) for n in result.scalars().all()]


@router.get("/closing-soon", response_model=list[ProcurementNoticeBrief])
async def list_closing_soon(
    days: int = Query(7, description="Päivien määrä"),
    db: AsyncSession = Depends(get_db),
):
    """Listaa pian sulkeutuvat ilmoitukset."""
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() + timedelta(days=days)
    
    result = await db.execute(
        select(ProcurementNotice)
        .where(
            ProcurementNotice.status.in_(["OPEN", "CLOSING"]),
            ProcurementNotice.deadline <= cutoff,
            ProcurementNotice.deadline >= func.now(),
        )
        .order_by(ProcurementNotice.deadline.asc())
    )
    return [ProcurementNoticeBrief.model_validate(n) for n in result.scalars().all()]


@router.get("/{notice_id}", response_model=ProcurementNoticeFull)
async def get_notice(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae hankintailmoituksen täysi profiili: erät, sopimukset."""
    result = await db.execute(
        select(ProcurementNotice)
        .options(
            selectinload(ProcurementNotice.lots),
            selectinload(ProcurementNotice.awards),
        )
        .where(ProcurementNotice.id == notice_id)
    )
    notice = result.scalar_one_or_none()
    if not notice:
        raise HTTPException(status_code=404, detail="Hankintailmoitusta ei löydy")
    return ProcurementNoticeFull.model_validate(notice)


@router.get("/by-hilma/{hilma_id}", response_model=ProcurementNoticeFull)
async def get_notice_by_hilma(
    hilma_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Hae ilmoitus HILMA-tunnisteella."""
    result = await db.execute(
        select(ProcurementNotice)
        .options(selectinload(ProcurementNotice.lots), selectinload(ProcurementNotice.awards))
        .where(ProcurementNotice.hilma_id == hilma_id)
    )
    notice = result.scalar_one_or_none()
    if not notice:
        raise HTTPException(status_code=404, detail=f"HILMA-tunniste {hilma_id} ei löydy")
    return ProcurementNoticeFull.model_validate(notice)


@router.get("/{notice_id}/awards", response_model=list[ContractAwardOut])
async def get_notice_awards(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae ilmoituksen sopimusten myönnöt."""
    result = await db.execute(
        select(ContractAward)
        .where(ContractAward.notice_id == notice_id)
        .order_by(desc(ContractAward.award_date))
    )
    return [ContractAwardOut.model_validate(a) for a in result.scalars().all()]


@router.get("/{notice_id}/matching-suppliers", response_model=list)
async def get_matching_suppliers(
    notice_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """
    AI-matchaus: etsi sopivat toimittajat ilmoitukselle.
    MVP: yksinkertainen CPV-koodin ja toimialan perusteella.
    Tulevaisuus: vektorihaulla (pgvector) ja ML-mallilla.
    """
    # Get notice
    notice_result = await db.execute(
        select(ProcurementNotice).where(ProcurementNotice.id == notice_id)
    )
    notice = notice_result.scalar_one_or_none()
    if not notice:
        raise HTTPException(status_code=404, detail="Ilmoitusta ei löydy")

    # Simple matching: find companies that have won similar CPV contracts
    cpv_prefix = (notice.cpv_main or "")[:2]

    result = await db.execute(
        select(
            Company.id,
            Company.name,
            Company.business_id,
            Company.city,
            Company.industry_label,
            func.count(ContractAward.id).label("won_similar"),
            func.coalesce(func.sum(ContractAward.contract_value), 0).label("total_value"),
        )
        .join(ContractAward, ContractAward.supplier_company_id == Company.id)
        .where(ContractAward.cpv_main.like(f"{cpv_prefix}%"))
        .group_by(Company.id)
        .order_by(desc("won_similar"), desc("total_value"))
        .limit(limit)
    )

    matches = []
    for row in result.all():
        matches.append({
            "company_id": str(row.id),
            "name": row.name,
            "business_id": row.business_id,
            "city": row.city,
            "industry": row.industry_label,
            "won_similar_contracts": row.won_similar,
            "total_similar_value": row.total_value,
            "match_type": "cpv_history",
        })

    return matches
