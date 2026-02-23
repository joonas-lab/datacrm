"""
DataCRM — Embedding Service
Generoi ja tallenna vektorirepresentaatiot hakua ja matchausta varten
"""

from uuid import UUID
from datetime import datetime

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Company, ProcurementNotice, PublicBuyer
from app.services.ai_core import embedding_client, log_ai_task


def build_company_embedding_text(company: Company) -> str:
    """
    Rakentaa yrityksen profiilista rikkaan tekstirepresentaation
    josta generoidaan embedding. Sisältää kaikki relevantit signaalit.
    """
    parts = [
        f"Yritys: {company.name}",
        f"Y-tunnus: {company.business_id}",
    ]

    if company.industry_label:
        parts.append(f"Toimiala: {company.industry_label}")
    if company.industry_code:
        parts.append(f"TOL-koodi: {company.industry_code}")
    if company.city:
        parts.append(f"Paikkakunta: {company.city}")
    if company.region:
        parts.append(f"Alue: {company.region}")
    if company.company_form:
        parts.append(f"Yritysmuoto: {company.company_form}")
    if company.employee_count:
        parts.append(f"Henkilöstö: {company.employee_count}")
    if company.website:
        parts.append(f"Verkkosivu: {company.website}")

    # AI industry codes if available
    if company.ai_industry_codes:
        parts.append(f"AI-toimialat: {', '.join(str(c) for c in company.ai_industry_codes)}")

    # Trade names
    if company.trade_names:
        parts.append(f"Aputoiminimet: {', '.join(str(n) for n in company.trade_names)}")

    return " | ".join(parts)


def build_notice_embedding_text(notice: ProcurementNotice) -> str:
    """
    Rakentaa hankintailmoituksesta tekstirepresentaation.
    Sisältää otsikon, kuvauksen, CPV:n ja ostajatiedot.
    """
    parts = [
        f"Hankinta: {notice.title}",
        f"Ostaja: {notice.buyer_name}",
    ]

    if notice.cpv_main_label:
        parts.append(f"CPV: {notice.cpv_main_label}")
    if notice.cpv_main:
        parts.append(f"CPV-koodi: {notice.cpv_main}")
    if notice.cpv_category:
        parts.append(f"Kategoria: {notice.cpv_category}")
    if notice.buyer_type:
        parts.append(f"Ostajatyyppi: {notice.buyer_type}")
    if notice.region:
        parts.append(f"Alue: {notice.region}")
    if notice.description:
        # Truncate description to keep embedding focused
        desc = notice.description[:1500]
        parts.append(f"Kuvaus: {desc}")
    if notice.threshold_type:
        parts.append(f"Kynnysarvo: {notice.threshold_type}")

    return " | ".join(parts)


def build_buyer_embedding_text(buyer: PublicBuyer) -> str:
    """Rakentaa hankintayksikön tekstirepresentaation."""
    parts = [
        f"Hankintayksikkö: {buyer.name}",
        f"Tyyppi: {buyer.buyer_type}",
    ]
    if buyer.region:
        parts.append(f"Alue: {buyer.region}")
    if buyer.strategy_summary:
        parts.append(f"Strategia: {buyer.strategy_summary}")
    if buyer.sustainability_goals:
        parts.append(f"Kestävyystavoitteet: {buyer.sustainability_goals}")
    return " | ".join(parts)


async def generate_company_embedding(
    db: AsyncSession,
    company_id: UUID,
) -> bool:
    """Generate and store embedding for a single company."""
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        return False

    embed_text = build_company_embedding_text(company)
    vector = await embedding_client.embed_single(embed_text)

    # Store using raw SQL (pgvector needs special handling)
    vector_str = "[" + ",".join(str(v) for v in vector) + "]"
    await db.execute(
        text("""
            UPDATE companies 
            SET embedding = CAST(:vector AS vector),
                embedding_text = :embed_text,
                embedding_updated_at = NOW()
            WHERE id = :company_id
        """),
        {"vector": vector_str, "embed_text": embed_text, "company_id": str(company_id)}
    )

    await log_ai_task(
        db, "EMBEDDING", "COMPANY", company_id,
        model=embedding_client.model,
        status="COMPLETED"
    )
    return True


async def generate_notice_embedding(
    db: AsyncSession,
    notice_id: UUID,
) -> bool:
    """Generate and store embedding for a procurement notice."""
    result = await db.execute(select(ProcurementNotice).where(ProcurementNotice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return False

    embed_text = build_notice_embedding_text(notice)
    vector = await embedding_client.embed_single(embed_text)

    vector_str = "[" + ",".join(str(v) for v in vector) + "]"
    await db.execute(
        text("""
            UPDATE procurement_notices
            SET embedding = CAST(:vector AS vector),
                embedding_text = :embed_text,
                embedding_updated_at = NOW()
            WHERE id = :notice_id
        """),
        {"vector": vector_str, "embed_text": embed_text, "notice_id": str(notice_id)}
    )

    await log_ai_task(
        db, "EMBEDDING", "NOTICE", notice_id,
        model=embedding_client.model,
        status="COMPLETED"
    )
    return True


async def generate_all_embeddings(
    db: AsyncSession,
    entity_type: str = "ALL",
    batch_size: int = 50,
) -> dict:
    """
    Batch-generate embeddings for all entities missing them.
    Returns counts of processed entities.
    """
    stats = {"companies": 0, "notices": 0, "buyers": 0}

    if entity_type in ("ALL", "COMPANY"):
        result = await db.execute(
            select(Company.id)
            .where(Company.embedding.is_(None))
            .limit(batch_size)
        )
        company_ids = [row[0] for row in result.all()]
        for cid in company_ids:
            await generate_company_embedding(db, cid)
            stats["companies"] += 1

    if entity_type in ("ALL", "NOTICE"):
        result = await db.execute(
            select(ProcurementNotice.id)
            .where(ProcurementNotice.embedding.is_(None))
            .limit(batch_size)
        )
        notice_ids = [row[0] for row in result.all()]
        for nid in notice_ids:
            await generate_notice_embedding(db, nid)
            stats["notices"] += 1

    if entity_type in ("ALL", "BUYER"):
        result = await db.execute(
            select(PublicBuyer.id)
            .where(PublicBuyer.embedding.is_(None))
            .limit(batch_size)
        )
        buyer_ids = [row[0] for row in result.all()]
        for bid in buyer_ids:
            buyer_result = await db.execute(select(PublicBuyer).where(PublicBuyer.id == bid))
            buyer = buyer_result.scalar_one_or_none()
            if buyer:
                embed_text = build_buyer_embedding_text(buyer)
                vector = await embedding_client.embed_single(embed_text)
                vector_str = "[" + ",".join(str(v) for v in vector) + "]"
                await db.execute(
                    text("""
                        UPDATE public_buyers
                        SET embedding = CAST(:vector AS vector),
                            embedding_text = :embed_text,
                            embedding_updated_at = NOW()
                        WHERE id = :buyer_id
                    """),
                    {"vector": vector_str, "embed_text": embed_text, "buyer_id": str(bid)}
                )
                stats["buyers"] += 1

    return stats


async def semantic_search_companies(
    db: AsyncSession,
    query: str,
    limit: int = 10,
    min_similarity: float = 0.3,
) -> list[dict]:
    """
    Semanttinen yrityshaku: etsi yrityksiä luonnollisella kielellä.
    Käyttää pgvector-kosinisamankaltaisuutta.
    """
    query_vector = await embedding_client.embed_single(query)
    vector_str = "[" + ",".join(str(v) for v in query_vector) + "]"

    result = await db.execute(
        text("""
            SELECT 
                id, business_id, name, city, industry_label,
                employee_count, credit_rating,
                1 - (embedding <=> CAST(:query_vec AS vector)) AS similarity
            FROM companies
            WHERE embedding IS NOT NULL
              AND 1 - (embedding <=> CAST(:query_vec AS vector)) >= :min_sim
            ORDER BY embedding <=> CAST(:query_vec AS vector)
            LIMIT :lim
        """),
        {"query_vec": vector_str, "min_sim": min_similarity, "lim": limit}
    )

    return [
        {
            "id": str(row.id),
            "business_id": row.business_id,
            "name": row.name,
            "city": row.city,
            "industry": row.industry_label,
            "employees": row.employee_count,
            "credit_rating": row.credit_rating,
            "similarity": round(float(row.similarity), 4),
        }
        for row in result.all()
    ]


async def semantic_search_notices(
    db: AsyncSession,
    query: str,
    limit: int = 10,
    status_filter: list[str] = None,
) -> list[dict]:
    """Semanttinen hankintahaku."""
    query_vector = await embedding_client.embed_single(query)
    vector_str = "[" + ",".join(str(v) for v in query_vector) + "]"

    status_clause = ""
    if status_filter:
        placeholders = ",".join(f"'{s}'" for s in status_filter)
        status_clause = f"AND status IN ({placeholders})"

    result = await db.execute(
        text(f"""
            SELECT 
                id, hilma_id, title, buyer_name, buyer_type,
                cpv_main_label, cpv_category, estimated_value,
                deadline, status, region,
                1 - (embedding <=> CAST(:query_vec AS vector)) AS similarity
            FROM procurement_notices
            WHERE embedding IS NOT NULL
              {status_clause}
            ORDER BY embedding <=> CAST(:query_vec AS vector)
            LIMIT :lim
        """),
        {"query_vec": vector_str, "lim": limit}
    )

    return [
        {
            "id": str(row.id),
            "hilma_id": row.hilma_id,
            "title": row.title,
            "buyer_name": row.buyer_name,
            "cpv_category": row.cpv_category,
            "estimated_value": row.estimated_value,
            "deadline": str(row.deadline) if row.deadline else None,
            "status": row.status,
            "similarity": round(float(row.similarity), 4),
        }
        for row in result.all()
    ]
