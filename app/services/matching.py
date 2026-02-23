"""
DataCRM — AI Matching Service
Älykäs yritys↔hankinta -matchaus: vektorihaku + CPV + historia + koko
"""

from uuid import UUID
from decimal import Decimal

from sqlalchemy import select, func, text, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    Company, ProcurementNotice, ContractAward, FinancialStatement
)
from app.services.ai_core import claude_client, embedding_client, log_ai_task


# ─── Score weights ────────────────────────────────────────────

WEIGHTS = {
    "vector": 0.40,      # Semanttinen samankaltaisuus (embedding)
    "cpv": 0.25,         # CPV-koodimatchaus (tarkka/osittainen)
    "history": 0.20,     # Aiemmat voitot vastaavassa kategoriassa
    "size": 0.15,        # Yrityksen koko suhteessa hankinnan arvoon
}


async def compute_cpv_score(
    company_cpv_history: list[str],
    notice_cpv: str,
) -> float:
    """
    CPV-koodipohjainen pisteet.
    Tarkka match (8 numeroa) = 1.0
    Luokkatason match (5 numeroa) = 0.7
    Ryhmätason match (3 numeroa) = 0.4
    Division match (2 numeroa) = 0.2
    Ei matchia = 0.0
    """
    if not notice_cpv or not company_cpv_history:
        return 0.0

    best = 0.0
    for hist_cpv in company_cpv_history:
        if hist_cpv == notice_cpv:
            return 1.0
        elif hist_cpv[:5] == notice_cpv[:5]:
            best = max(best, 0.7)
        elif hist_cpv[:3] == notice_cpv[:3]:
            best = max(best, 0.4)
        elif hist_cpv[:2] == notice_cpv[:2]:
            best = max(best, 0.2)
    return best


async def compute_size_score(
    company_revenue: int | None,
    notice_value: int | None,
) -> float:
    """
    Onko yritys oikean kokoinen hankintaan nähden?
    Ihanteellinen: hankinnan arvo = 5-30% yrityksen liikevaihdosta.
    """
    if not company_revenue or not notice_value or company_revenue == 0:
        return 0.3  # Neutraali jos dataa puuttuu

    ratio = notice_value / company_revenue

    if 0.01 <= ratio <= 0.05:
        return 0.9   # Hyvä: pieni hankinta suurelle yritykselle
    elif 0.05 < ratio <= 0.15:
        return 1.0   # Ihanteellinen
    elif 0.15 < ratio <= 0.30:
        return 0.8   # OK: merkittävä mutta hallittava
    elif 0.30 < ratio <= 0.50:
        return 0.5   # Riski: hyvin suuri suhteessa liikevaihtoon
    elif ratio > 0.50:
        return 0.2   # Korkea riski
    else:
        return 0.4   # Hyvin pieni hankinta


async def compute_history_score(
    db: AsyncSession,
    company_id: UUID,
    cpv_prefix: str,
) -> float:
    """
    Kuinka paljon kokemusta yrityksellä on vastaavista hankinnoista?
    Perustuu voitettuihin sopimuksiin samassa CPV-kategoriassa.
    """
    if not cpv_prefix:
        return 0.0

    result = await db.execute(
        select(func.count(ContractAward.id))
        .where(
            ContractAward.supplier_company_id == company_id,
            ContractAward.cpv_main.like(f"{cpv_prefix[:2]}%")
        )
    )
    won_count = result.scalar() or 0

    if won_count >= 10:
        return 1.0
    elif won_count >= 5:
        return 0.8
    elif won_count >= 2:
        return 0.6
    elif won_count >= 1:
        return 0.4
    return 0.0


async def match_companies_to_notice(
    db: AsyncSession,
    notice_id: UUID,
    limit: int = 20,
    include_reasoning: bool = True,
) -> list[dict]:
    """
    Pääfunktio: etsi parhaat toimittajat hankintailmoitukselle.
    
    Pipeline:
    1. Vektorihaku: etsi 50 semanttisesti lähintä yritystä
    2. CPV-matchaus: pisteytä CPV-koodihistorian perusteella
    3. Historiapisteytys: aiemmat voitot samasta kategoriasta
    4. Kokopisteytys: yrityksen liikevaihto vs. hankinnan arvo
    5. Yhdistetty pisteytys: painotettu keskiarvo
    6. (Optio) Claude-analyysi top-matcheille
    """

    # Hae ilmoitus
    notice_result = await db.execute(
        select(ProcurementNotice).where(ProcurementNotice.id == notice_id)
    )
    notice = notice_result.scalar_one_or_none()
    if not notice:
        return []

    # 1. Vektorihaku — hae semanttisesti lähimmät yritykset
    candidates = []

    if notice.embedding is not None:
        # Käytä talletettua embedding-vektoria
        vector_results = await db.execute(
            text("""
                SELECT 
                    c.id, c.business_id, c.name, c.city, c.industry_label,
                    c.employee_count, c.credit_rating,
                    1 - (c.embedding <=> pn.embedding) AS vector_sim
                FROM companies c, procurement_notices pn
                WHERE pn.id = :notice_id
                  AND c.embedding IS NOT NULL
                  AND c.status = 'ACTIVE'
                ORDER BY c.embedding <=> pn.embedding
                LIMIT 50
            """),
            {"notice_id": str(notice_id)}
        )
        for row in vector_results.all():
            candidates.append({
                "company_id": row.id,
                "business_id": row.business_id,
                "name": row.name,
                "city": row.city,
                "industry": row.industry_label,
                "employees": row.employee_count,
                "credit_rating": row.credit_rating,
                "vector_score": float(row.vector_sim),
            })
    else:
        # Fallback: hae kaikki yritykset joilla on sopimuksia
        fallback = await db.execute(
            select(Company)
            .where(Company.status == "ACTIVE")
            .limit(50)
        )
        for c in fallback.scalars().all():
            candidates.append({
                "company_id": c.id,
                "business_id": c.business_id,
                "name": c.name,
                "city": c.city,
                "industry": c.industry_label,
                "employees": c.employee_count,
                "credit_rating": c.credit_rating,
                "vector_score": 0.5,  # Neutraali
            })

    # 2-4. Pisteytä jokainen kandidaatti
    cpv_main = notice.cpv_main or ""

    for cand in candidates:
        # CPV-historia
        cpv_hist_result = await db.execute(
            select(ContractAward.cpv_main)
            .where(ContractAward.supplier_company_id == cand["company_id"])
            .where(ContractAward.cpv_main.isnot(None))
            .distinct()
        )
        cpv_history = [r[0] for r in cpv_hist_result.all()]
        cand["cpv_score"] = await compute_cpv_score(cpv_history, cpv_main)

        # Historia
        cand["history_score"] = await compute_history_score(
            db, cand["company_id"], cpv_main
        )

        # Koko
        rev_result = await db.execute(
            select(FinancialStatement.revenue)
            .where(FinancialStatement.company_id == cand["company_id"])
            .order_by(desc(FinancialStatement.fiscal_year))
            .limit(1)
        )
        latest_revenue = rev_result.scalar()
        cand["size_score"] = await compute_size_score(
            latest_revenue, notice.estimated_value
        )

        # Yhdistetty pisteytys
        cand["combined_score"] = round(
            cand["vector_score"] * WEIGHTS["vector"]
            + cand["cpv_score"] * WEIGHTS["cpv"]
            + cand["history_score"] * WEIGHTS["history"]
            + cand["size_score"] * WEIGHTS["size"],
            4,
        )

    # Järjestä ja rajaa
    candidates.sort(key=lambda c: c["combined_score"], reverse=True)
    top_matches = candidates[:limit]

    # 5. Claude-analyysi top 5 matchille (optionaalinen)
    if include_reasoning and top_matches:
        top_for_analysis = top_matches[:5]
        reasoning = await generate_match_reasoning(notice, top_for_analysis)
        for match, reason in zip(top_for_analysis, reasoning):
            match["match_reasoning"] = reason

    # Cache results
    for match in top_matches:
        await db.execute(
            text("""
                INSERT INTO ai_match_results 
                (company_id, notice_id, vector_score, cpv_score, history_score, 
                 size_score, combined_score, match_reasoning)
                VALUES (:cid, :nid, :vs, :cs, :hs, :ss, :combined, :reasoning)
                ON CONFLICT (company_id, notice_id) 
                DO UPDATE SET 
                    vector_score = :vs, cpv_score = :cs, history_score = :hs,
                    size_score = :ss, combined_score = :combined, 
                    match_reasoning = :reasoning, computed_at = NOW()
            """),
            {
                "cid": str(match["company_id"]),
                "nid": str(notice_id),
                "vs": match["vector_score"],
                "cs": match["cpv_score"],
                "hs": match["history_score"],
                "ss": match["size_score"],
                "combined": match["combined_score"],
                "reasoning": match.get("match_reasoning", ""),
            }
        )

    # Format response
    return [
        {
            "company_id": str(m["company_id"]),
            "business_id": m["business_id"],
            "name": m["name"],
            "city": m["city"],
            "industry": m["industry"],
            "employees": m["employees"],
            "credit_rating": m["credit_rating"],
            "scores": {
                "combined": m["combined_score"],
                "vector": round(m["vector_score"], 4),
                "cpv": round(m["cpv_score"], 4),
                "history": round(m["history_score"], 4),
                "size": round(m["size_score"], 4),
            },
            "match_reasoning": m.get("match_reasoning"),
        }
        for m in top_matches
    ]


async def generate_match_reasoning(
    notice: ProcurementNotice,
    matches: list[dict],
) -> list[str]:
    """
    Generoi Claude-selitys miksi kukin yritys sopii hankintaan.
    Batch-käsittely tehokkuuden vuoksi.
    """
    if not matches:
        return []

    companies_text = "\n".join([
        f"- {m['name']} ({m['industry'] or '?'}), "
        f"{m['employees'] or '?'} hlö, {m['city'] or '?'}, "
        f"pisteet: vektori={m['vector_score']:.2f} cpv={m['cpv_score']:.2f} "
        f"historia={m['history_score']:.2f} koko={m['size_score']:.2f}"
        for m in matches
    ])

    prompt = f"""Analysoi seuraavat yritykset suhteessa julkiseen hankintaan.

HANKINTA:
- Otsikko: {notice.title}
- Ostaja: {notice.buyer_name}
- CPV: {notice.cpv_main_label or notice.cpv_main}
- Arvo: {notice.estimated_value} senttiä
- Alue: {notice.region}

YRITYKSET:
{companies_text}

Anna jokaiselle yritykselle 1-2 lauseen arvio suomeksi.
Kerro miksi yritys sopii tai ei sovi tähän hankintaan.
Vastaa JSON-listana: [{{"name": "...", "reasoning": "..."}}]
Vastaa VAIN JSON, ei muuta tekstiä."""

    result = await claude_client.generate(
        prompt=prompt,
        system="Olet julkisten hankintojen asiantuntija Suomessa. Analysoit yritys-hankinta-soveltuvuutta.",
        max_tokens=1500,
        temperature=0.2,
    )

    # Parse response
    try:
        import json
        text = result["text"].strip()
        # Remove markdown fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0]
        parsed = json.loads(text)
        
        # Map back to match order
        reasoning_map = {item["name"]: item["reasoning"] for item in parsed}
        return [reasoning_map.get(m["name"], "") for m in matches]
    except (json.JSONDecodeError, KeyError):
        return [result["text"]] * len(matches)


async def find_matching_notices_for_company(
    db: AsyncSession,
    company_id: UUID,
    limit: int = 10,
    open_only: bool = True,
) -> list[dict]:
    """
    Käänteinen matchaus: etsi yritykselle sopivat avoimet hankinnat.
    Käyttää yrityksen embedding-vektoria.
    """
    status_clause = "AND pn.status IN ('OPEN', 'CLOSING')" if open_only else ""

    result = await db.execute(
        text(f"""
            SELECT
                pn.id, pn.hilma_id, pn.title, pn.buyer_name,
                pn.cpv_main_label, pn.cpv_category, pn.estimated_value,
                pn.deadline, pn.status, pn.region,
                1 - (pn.embedding <=> c.embedding) AS similarity
            FROM procurement_notices pn, companies c
            WHERE c.id = :company_id
              AND c.embedding IS NOT NULL
              AND pn.embedding IS NOT NULL
              {status_clause}
            ORDER BY pn.embedding <=> c.embedding
            LIMIT :lim
        """),
        {"company_id": str(company_id), "lim": limit}
    )

    return [
        {
            "notice_id": str(row.id),
            "hilma_id": row.hilma_id,
            "title": row.title,
            "buyer_name": row.buyer_name,
            "cpv_category": row.cpv_category,
            "estimated_value": row.estimated_value,
            "deadline": str(row.deadline) if row.deadline else None,
            "status": row.status,
            "region": row.region,
            "similarity": round(float(row.similarity), 4),
        }
        for row in result.all()
    ]
