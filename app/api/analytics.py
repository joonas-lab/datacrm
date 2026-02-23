"""
DataCRM — Analytics API
Dashboard-tilastot, CPV-analytiikka, alue- ja aikajanat
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, desc, extract, case, literal_column
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.database import (
    Company, PublicBuyer, ProcurementNotice, ContractAward, Signal
)
from app.models.schemas import (
    DashboardStats, CPVCategoryStats, RegionStats,
    TimelinePoint, ProcurementAnalytics
)

router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Päädasboardin yhteenvetotilastot."""
    
    companies = (await db.execute(select(func.count(Company.id)))).scalar() or 0
    buyers = (await db.execute(select(func.count(PublicBuyer.id)))).scalar() or 0
    
    open_notices = (await db.execute(
        select(func.count(ProcurementNotice.id))
        .where(ProcurementNotice.status.in_(["OPEN", "CLOSING"]))
    )).scalar() or 0
    
    total_notices = (await db.execute(
        select(func.count(ProcurementNotice.id))
    )).scalar() or 0
    
    total_value = (await db.execute(
        select(func.coalesce(func.sum(ProcurementNotice.estimated_value), 0))
    )).scalar() or 0
    
    total_budget = (await db.execute(
        select(func.coalesce(func.sum(PublicBuyer.procurement_budget), 0))
    )).scalar() or 0
    
    recent_signals = (await db.execute(
        select(func.count(Signal.id))
        .where(Signal.created_at >= func.now() - literal_column("interval '24 hours'"))
    )).scalar() or 0

    return DashboardStats(
        total_companies=companies,
        total_buyers=buyers,
        open_notices=open_notices,
        total_notices=total_notices,
        total_procurement_value=total_value,
        total_buyer_budget=total_budget,
        recent_signals=recent_signals,
    )


@router.get("/public-dashboard")
async def get_public_dashboard(db: AsyncSession = Depends(get_db)):
    """Julkisen sektorin dashboard — kaikki analytiikka yhdessä vastauksessa."""
    
    # Open notices summary
    open_result = await db.execute(
        select(func.count(ProcurementNotice.id), func.coalesce(func.sum(ProcurementNotice.estimated_value), 0))
        .where(ProcurementNotice.status.in_(["OPEN", "CLOSING"]))
    )
    open_count, open_value = open_result.one()

    # By buyer type
    buyer_type_result = await db.execute(
        select(
            ProcurementNotice.buyer_type,
            func.count(ProcurementNotice.id).label("count"),
            func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("value")
        )
        .group_by(ProcurementNotice.buyer_type)
        .order_by(desc("value"))
    )
    by_buyer_type = {
        row.buyer_type: {"count": row.count, "value": row.value}
        for row in buyer_type_result.all()
    }

    # By CPV category
    cpv_result = await db.execute(
        select(
            ProcurementNotice.cpv_category,
            func.count(ProcurementNotice.id).label("count"),
            func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("total_value"),
            func.coalesce(func.avg(ProcurementNotice.estimated_value), 0).label("avg_value"),
            func.count(ProcurementNotice.id).filter(
                ProcurementNotice.status.in_(["OPEN", "CLOSING"])
            ).label("open_count")
        )
        .where(ProcurementNotice.cpv_category.isnot(None))
        .group_by(ProcurementNotice.cpv_category)
        .order_by(desc("total_value"))
    )
    by_cpv = [
        {
            "cpv_category": row.cpv_category,
            "notice_count": row.count,
            "total_value": row.total_value,
            "avg_value": int(row.avg_value),
            "open_count": row.open_count,
        }
        for row in cpv_result.all()
    ]

    # By region
    region_result = await db.execute(
        select(
            ProcurementNotice.region,
            func.count(ProcurementNotice.id).label("count"),
            func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("value"),
        )
        .where(ProcurementNotice.region.isnot(None))
        .group_by(ProcurementNotice.region)
        .order_by(desc("value"))
    )
    by_region = [
        {"region": row.region, "notice_count": row.count, "total_value": row.value}
        for row in region_result.all()
    ]

    # Monthly timeline (last 6 months)
    timeline_result = await db.execute(
        select(
            extract("year", ProcurementNotice.publish_date).label("year"),
            extract("month", ProcurementNotice.publish_date).label("month"),
            func.count(ProcurementNotice.id).label("count"),
            func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("value"),
        )
        .where(ProcurementNotice.publish_date.isnot(None))
        .group_by("year", "month")
        .order_by("year", "month")
        .limit(12)
    )
    timeline = [
        {
            "month": f"{int(row.year)}-{int(row.month):02d}",
            "notice_count": row.count,
            "total_value": row.value,
        }
        for row in timeline_result.all()
    ]

    # Top buyers by budget
    buyers_result = await db.execute(
        select(PublicBuyer)
        .order_by(desc(PublicBuyer.procurement_budget))
        .limit(10)
    )
    top_buyers = [
        {
            "id": str(b.id),
            "name": b.name,
            "buyer_type": b.buyer_type,
            "region": b.region,
            "procurement_budget": b.procurement_budget,
            "framework_agreements": b.active_framework_agreements,
            "expiring_contracts": b.expiring_contracts_12m,
            "sustainability_score": b.sustainability_score,
        }
        for b in buyers_result.scalars().all()
    ]

    return {
        "summary": {
            "open_notices": open_count,
            "open_value": open_value,
            "total_buyers": (await db.execute(select(func.count(PublicBuyer.id)))).scalar() or 0,
            "total_buyer_budget": (await db.execute(select(func.coalesce(func.sum(PublicBuyer.procurement_budget), 0)))).scalar() or 0,
        },
        "by_buyer_type": by_buyer_type,
        "by_cpv": by_cpv,
        "by_region": by_region,
        "timeline": timeline,
        "top_buyers": top_buyers,
    }


@router.get("/procurement/cpv-stats", response_model=list[CPVCategoryStats])
async def get_cpv_stats(
    year: int = Query(None, description="Vuosi (oletus: kuluva)"),
    db: AsyncSession = Depends(get_db),
):
    """CPV-kategoriakohtainen hankintatilasto."""
    query = select(
        ProcurementNotice.cpv_category,
        func.count(ProcurementNotice.id).label("notice_count"),
        func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("total_value"),
        func.coalesce(func.avg(ProcurementNotice.estimated_value), 0).label("avg_value"),
        func.count(ProcurementNotice.id).filter(
            ProcurementNotice.status.in_(["OPEN", "CLOSING"])
        ).label("open_count"),
    ).where(ProcurementNotice.cpv_category.isnot(None))

    if year:
        query = query.where(extract("year", ProcurementNotice.publish_date) == year)

    query = query.group_by(ProcurementNotice.cpv_category).order_by(desc("total_value"))

    result = await db.execute(query)
    return [
        CPVCategoryStats(
            cpv_category=row.cpv_category,
            notice_count=row.notice_count,
            total_value=row.total_value,
            avg_value=int(row.avg_value),
            open_count=row.open_count,
        )
        for row in result.all()
    ]


@router.get("/procurement/region-stats", response_model=list[RegionStats])
async def get_region_stats(db: AsyncSession = Depends(get_db)):
    """Hankintatilastot alueittain."""
    result = await db.execute(
        select(
            ProcurementNotice.region,
            func.count(ProcurementNotice.id).label("count"),
            func.coalesce(func.sum(ProcurementNotice.estimated_value), 0).label("value"),
        )
        .where(ProcurementNotice.region.isnot(None))
        .group_by(ProcurementNotice.region)
        .order_by(desc("value"))
    )
    
    # Count distinct buyers per region
    buyer_counts = {}
    br = await db.execute(
        select(PublicBuyer.region, func.count(PublicBuyer.id))
        .group_by(PublicBuyer.region)
    )
    for row in br.all():
        buyer_counts[row[0]] = row[1]

    return [
        RegionStats(
            region=row.region,
            notice_count=row.count,
            total_value=row.value,
            buyer_count=buyer_counts.get(row.region, 0),
        )
        for row in result.all()
    ]
