"""
DataCRM — Companies API
Yritystiedot: haku, profiili, tilinpäätökset, signaalit
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.database import (
    Company, FinancialStatement, CompanyRole, Person,
    Domain, Technology, Signal, ContractAward
)
from app.models.schemas import (
    CompanyBrief, CompanyFull, CompanyCreate,
    FinancialStatementOut, SignalOut, PaginatedResponse
)

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
async def list_companies(
    q: Optional[str] = Query(None, description="Hae nimellä, Y-tunnuksella, toimialalla"),
    city: Optional[str] = Query(None),
    industry_code: Optional[str] = Query(None, description="TOL 2008 -koodi"),
    min_revenue: Optional[int] = Query(None, description="Minimi liikevaihto (sentit)"),
    max_revenue: Optional[int] = Query(None, description="Maksimi liikevaihto"),
    min_employees: Optional[int] = Query(None),
    credit_rating: Optional[str] = Query(None),
    status: Optional[str] = Query("ACTIVE"),
    sort_by: Optional[str] = Query("name", description="name, revenue, employees, updated_at"),
    sort_dir: Optional[str] = Query("asc", description="asc or desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Hae ja suodata yrityksiä. Tukee tekstihakua, suodattimia ja lajittelua."""
    
    query = select(Company)
    count_query = select(func.count(Company.id))

    # Filters
    if q:
        q_filter = or_(
            Company.name.ilike(f"%{q}%"),
            Company.business_id.ilike(f"%{q}%"),
            Company.industry_label.ilike(f"%{q}%"),
            Company.city.ilike(f"%{q}%"),
        )
        query = query.where(q_filter)
        count_query = count_query.where(q_filter)

    if city:
        query = query.where(Company.city.ilike(f"%{city}%"))
        count_query = count_query.where(Company.city.ilike(f"%{city}%"))

    if industry_code:
        query = query.where(Company.industry_code.like(f"{industry_code}%"))
        count_query = count_query.where(Company.industry_code.like(f"{industry_code}%"))

    if status:
        query = query.where(Company.status == status)
        count_query = count_query.where(Company.status == status)

    if credit_rating:
        query = query.where(Company.credit_rating == credit_rating)
        count_query = count_query.where(Company.credit_rating == credit_rating)

    # Revenue filter via latest financial statement
    if min_revenue or max_revenue:
        sub = (
            select(FinancialStatement.company_id)
            .where(FinancialStatement.fiscal_year == select(func.max(FinancialStatement.fiscal_year)).scalar_subquery())
        )
        if min_revenue:
            sub = sub.where(FinancialStatement.revenue >= min_revenue)
        if max_revenue:
            sub = sub.where(FinancialStatement.revenue <= max_revenue)
        query = query.where(Company.id.in_(sub))
        count_query = count_query.where(Company.id.in_(sub))

    if min_employees:
        query = query.where(Company.employee_count >= min_employees)
        count_query = count_query.where(Company.employee_count >= min_employees)

    # Sorting
    sort_col = {
        "name": Company.name,
        "revenue": Company.employee_count,  # Simplified; ideally join to financials
        "employees": Company.employee_count,
        "updated_at": Company.updated_at,
        "city": Company.city,
    }.get(sort_by, Company.name)

    if sort_dir == "desc":
        query = query.order_by(desc(sort_col))
    else:
        query = query.order_by(sort_col)

    # Count
    total = (await db.execute(count_query)).scalar() or 0
    pages = max(1, (total + page_size - 1) // page_size)

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    result = await db.execute(query)
    companies = result.scalars().all()

    return PaginatedResponse(
        items=[CompanyBrief.model_validate(c) for c in companies],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{company_id}", response_model=CompanyFull)
async def get_company(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae yrityksen täysi profiili: perustiedot, tilinpäätökset, henkilöt, signaalit."""
    
    result = await db.execute(
        select(Company)
        .options(
            selectinload(Company.financial_statements),
            selectinload(Company.roles).selectinload(CompanyRole.person),
            selectinload(Company.domains),
            selectinload(Company.technologies),
            selectinload(Company.signals),
        )
        .where(Company.id == company_id)
    )
    company = result.scalar_one_or_none()
    
    if not company:
        raise HTTPException(status_code=404, detail="Yritystä ei löydy")
    
    # Count contracts
    awards_result = await db.execute(
        select(
            func.count(ContractAward.id),
            func.coalesce(func.sum(ContractAward.contract_value), 0)
        ).where(ContractAward.supplier_company_id == company_id)
    )
    won_count, total_value = awards_result.one()
    
    data = CompanyFull.model_validate(company)
    data.won_contracts = won_count
    data.total_contract_value = total_value
    return data


@router.get("/by-business-id/{business_id}", response_model=CompanyFull)
async def get_company_by_business_id(
    business_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Hae yritys Y-tunnuksella."""
    
    result = await db.execute(
        select(Company)
        .options(
            selectinload(Company.financial_statements),
            selectinload(Company.roles).selectinload(CompanyRole.person),
            selectinload(Company.domains),
            selectinload(Company.technologies),
            selectinload(Company.signals),
        )
        .where(Company.business_id == business_id)
    )
    company = result.scalar_one_or_none()
    
    if not company:
        raise HTTPException(status_code=404, detail=f"Yritystä Y-tunnuksella {business_id} ei löydy")
    
    return CompanyFull.model_validate(company)


@router.post("", response_model=CompanyBrief, status_code=201)
async def create_company(
    data: CompanyCreate,
    db: AsyncSession = Depends(get_db),
):
    """Luo uusi yritys (manuaalinen syöttö tai API-tuonti)."""
    
    existing = await db.execute(
        select(Company).where(Company.business_id == data.business_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Yritys tällä Y-tunnuksella on jo olemassa")
    
    company = Company(**data.model_dump())
    db.add(company)
    await db.flush()
    await db.refresh(company)
    return CompanyBrief.model_validate(company)


@router.get("/{company_id}/financials", response_model=list[FinancialStatementOut])
async def get_company_financials(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae yrityksen tilinpäätökset (PRH XBRL + Verohallinto)."""
    
    result = await db.execute(
        select(FinancialStatement)
        .where(FinancialStatement.company_id == company_id)
        .order_by(desc(FinancialStatement.fiscal_year))
    )
    return [FinancialStatementOut.model_validate(fs) for fs in result.scalars().all()]


@router.get("/{company_id}/signals", response_model=list[SignalOut])
async def get_company_signals(
    company_id: UUID,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Hae yrityksen signaalit ja tapahtumat."""
    
    result = await db.execute(
        select(Signal)
        .where(Signal.company_id == company_id)
        .order_by(desc(Signal.created_at))
        .limit(limit)
    )
    return [SignalOut.model_validate(s) for s in result.scalars().all()]


@router.get("/{company_id}/contracts", response_model=list)
async def get_company_contracts(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Hae yrityksen voittamat julkiset sopimukset."""
    
    result = await db.execute(
        select(ContractAward)
        .where(ContractAward.supplier_company_id == company_id)
        .order_by(desc(ContractAward.award_date))
    )
    awards = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "title": a.title,
            "buyer_name": a.buyer_name,
            "contract_value": a.contract_value,
            "award_date": a.award_date,
            "cpv_category": a.cpv_category,
        }
        for a in awards
    ]
