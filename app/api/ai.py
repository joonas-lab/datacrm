"""
DataCRM — AI API Endpoints
Semanttinen haku, matchaus, tiivistelmät, toimialaluokittelu, kustannusseuranta
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.embeddings import (
    semantic_search_companies,
    semantic_search_notices,
    generate_all_embeddings,
    generate_company_embedding,
    generate_notice_embedding,
)
from app.services.matching import (
    match_companies_to_notice,
    find_matching_notices_for_company,
)
from app.services.summarization import (
    summarize_notice,
    summarize_company,
    summarize_buyer_profile,
)
from app.services.classification import (
    classify_company,
    classify_all_companies,
    seed_industry_segments,
)

router = APIRouter()


# ═══════════════════════════════════════════════════════════════
# SEMANTTINEN HAKU
# ═══════════════════════════════════════════════════════════════

@router.get("/search/companies")
async def ai_search_companies(
    q: str = Query(..., description="Luonnollinen kielinen haku, esim. 'tamperelaisia IT-konsulttiyrityksiä'"),
    limit: int = Query(10, ge=1, le=50),
    min_similarity: float = Query(0.3, ge=0, le=1),
    db: AsyncSession = Depends(get_db),
):
    """
    Semanttinen yrityshaku — etsi yrityksiä luonnollisella kielellä.
    
    Esimerkkejä:
    - "suuria IT-palveluyrityksiä Helsingissä"
    - "metsäkoneiden valmistajia"
    - "digitaalisia konsulttiyrityksiä julkiselle sektorille"
    - "rakennusalan yrityksiä joilla hyvä luottoluokitus"
    
    Käyttää pgvector-kosinisamankaltaisuutta yritysprofiilien
    embedding-vektorien kanssa.
    """
    results = await semantic_search_companies(db, q, limit, min_similarity)
    return {
        "query": q,
        "results": results,
        "count": len(results),
        "method": "vector_cosine_similarity",
    }


@router.get("/search/notices")
async def ai_search_notices(
    q: str = Query(..., description="Luonnollinen haku, esim. 'tietojärjestelmähankintoja Pirkanmaalla'"),
    limit: int = Query(10, ge=1, le=50),
    status: Optional[str] = Query(None, description="OPEN, CLOSING, CLOSED, AWARDED"),
    db: AsyncSession = Depends(get_db),
):
    """
    Semanttinen hankintahaku — etsi ilmoituksia luonnollisella kielellä.
    
    Esimerkkejä:
    - "terveydenhuollon IT-järjestelmiä"
    - "sähköbussien hankintoja"
    - "rakennusurakat hyvinvointialueille"
    """
    status_filter = [status] if status else None
    results = await semantic_search_notices(db, q, limit, status_filter)
    return {
        "query": q,
        "results": results,
        "count": len(results),
    }


# ═══════════════════════════════════════════════════════════════
# ÄLYKÄS MATCHAUS
# ═══════════════════════════════════════════════════════════════

@router.get("/match/notice/{notice_id}/suppliers")
async def ai_match_suppliers(
    notice_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    include_reasoning: bool = Query(True, description="Sisällytä Claude-analyysi"),
    db: AsyncSession = Depends(get_db),
):
    """
    Etsi hankintailmoitukselle sopivimmat toimittajat.
    
    Käyttää 4-signaalin pisteytystä:
    - **Vektori (40%)**: Semanttinen samankaltaisuus yrityksen ja hankinnan välillä
    - **CPV (25%)**: CPV-koodihistorian matchaus (tarkka → osittainen)
    - **Historia (20%)**: Aiemmat voitot vastaavissa hankinnoissa
    - **Koko (15%)**: Yrityksen koko suhteessa hankinnan arvoon
    
    Optio: Claude analysoi top 5 matchin sopivuuden ja antaa perustelun.
    """
    results = await match_companies_to_notice(
        db, notice_id, limit, include_reasoning
    )
    if not results:
        raise HTTPException(status_code=404, detail="Ilmoitusta ei löydy tai matcheja ei ole")
    return {
        "notice_id": str(notice_id),
        "matches": results,
        "count": len(results),
        "scoring_weights": {
            "vector_similarity": "40%",
            "cpv_match": "25%",
            "win_history": "20%",
            "size_fit": "15%",
        },
    }


@router.get("/match/company/{company_id}/notices")
async def ai_match_notices(
    company_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    open_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """
    Etsi yritykselle sopivimmat avoimet hankinnat.
    Käänteinen matchaus: yrityksen profiili vs. hankintailmoitukset.
    """
    results = await find_matching_notices_for_company(
        db, company_id, limit, open_only
    )
    return {
        "company_id": str(company_id),
        "matching_notices": results,
        "count": len(results),
    }


# ═══════════════════════════════════════════════════════════════
# AI-TIIVISTELMÄT
# ═══════════════════════════════════════════════════════════════

@router.post("/summarize/notice/{notice_id}")
async def ai_summarize_notice(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Generoi hankintailmoituksesta rakenteinen tiivistelmä Claudella.
    
    Palauttaa:
    - Tiivistelmä (2-4 lausetta)
    - Tärkeimmät vaatimukset
    - Avainsanat
    - Sopivat toimialat
    - Hankinnan monimutkaisuus
    """
    result = await summarize_notice(db, notice_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/summarize/company/{company_id}")
async def ai_summarize_company(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Generoi yritysprofiilista älykäs liiketoiminta-analyysi Claudella.
    
    Palauttaa:
    - Yritysanalyysi
    - Markkinapositio
    - Taloudellinen tila-arvio
    - Julkisen sektorin profiili
    - Vahvuudet ja riskit
    """
    result = await summarize_company(db, company_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/summarize/buyer/{buyer_id}")
async def ai_summarize_buyer(
    buyer_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Generoi hankintayksikön strateginen profiilianalyysi.
    
    Palauttaa:
    - Profiiliyhteenveto
    - Hankintapainopisteet
    - Myyntimahdollisuudet
    - Tulevat tarpeet
    - Lähestymissuositus
    """
    result = await summarize_buyer_profile(db, buyer_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ═══════════════════════════════════════════════════════════════
# AI-TOIMIALALUOKITTELU
# ═══════════════════════════════════════════════════════════════

@router.post("/classify/company/{company_id}")
async def ai_classify_company(
    company_id: UUID,
    top_k: int = Query(5, ge=1, le=20),
    use_llm: bool = Query(True, description="Käytä Claude-luokittelua"),
    use_embedding: bool = Query(True, description="Käytä embedding-matchausta"),
    db: AsyncSession = Depends(get_db),
):
    """
    Luokittele yritys 700+ toimialasegmenttiin.
    
    Dual approach:
    1. **Claude API**: Analysoi yritysprofiili, valitsee segmentit
    2. **Embedding**: Kosinisamankaltaisuus segmenttivektoreihin
    3. **Yhdistelmä**: Molemmat vahvistavat toisiaan → korkeampi luottamus
    """
    result = await classify_company(db, company_id, use_llm, use_embedding, top_k)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/classify/batch")
async def ai_classify_batch(
    batch_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Luokittele erä luokittelemattomia yrityksiä."""
    results = await classify_all_companies(db, batch_size)
    return results


@router.get("/classify/segments")
async def list_segments(
    level: Optional[int] = Query(None, description="Hierarkiataso: 0=pää, 1=ala, 2=mikro"),
    parent: Optional[str] = Query(None, description="Parent segment code"),
    db: AsyncSession = Depends(get_db),
):
    """Listaa kaikki toimialasegmentit."""
    query = "SELECT segment_code, segment_name_fi, parent_code, level FROM ai_industry_segments WHERE 1=1"
    params = {}
    if level is not None:
        query += " AND level = :level"
        params["level"] = level
    if parent:
        query += " AND parent_code = :parent"
        params["parent"] = parent
    query += " ORDER BY level, segment_code"

    result = await db.execute(text(query), params)
    return [
        {
            "code": row.segment_code,
            "name": row.segment_name_fi,
            "parent": row.parent_code,
            "level": row.level,
        }
        for row in result.all()
    ]


# ═══════════════════════════════════════════════════════════════
# EMBEDDING MANAGEMENT
# ═══════════════════════════════════════════════════════════════

@router.post("/embeddings/generate")
async def generate_embeddings(
    entity_type: str = Query("ALL", description="ALL, COMPANY, NOTICE, BUYER"),
    batch_size: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """
    Generoi puuttuvat embeddings batch-ajona.
    Käynnistää taustaprosessin joka luo vektorirepresentaatiot
    kaikille entiteeteille joilta ne puuttuvat.
    """
    stats = await generate_all_embeddings(db, entity_type, batch_size)
    return {
        "generated": stats,
        "message": f"Generoitu embeddings: {sum(stats.values())} entiteettiä",
    }


@router.post("/embeddings/company/{company_id}")
async def generate_single_company_embedding(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Generoi tai päivitä yksittäisen yrityksen embedding."""
    success = await generate_company_embedding(db, company_id)
    if not success:
        raise HTTPException(status_code=404, detail="Yritystä ei löydy")
    return {"status": "ok", "company_id": str(company_id)}


@router.post("/embeddings/notice/{notice_id}")
async def generate_single_notice_embedding(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Generoi tai päivitä yksittäisen ilmoituksen embedding."""
    success = await generate_notice_embedding(db, notice_id)
    if not success:
        raise HTTPException(status_code=404, detail="Ilmoitusta ei löydy")
    return {"status": "ok", "notice_id": str(notice_id)}


# ═══════════════════════════════════════════════════════════════
# SETUP & MONITORING
# ═══════════════════════════════════════════════════════════════

@router.post("/setup/seed-segments")
async def setup_seed_segments(db: AsyncSession = Depends(get_db)):
    """Alusta toimialasegmentit tietokantaan."""
    count = await seed_industry_segments(db)
    return {"segments_created": count}


@router.get("/costs")
async def ai_cost_summary(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """
    AI-kustannusseuranta: tokenit, kustannukset, käyttö.
    """
    result = await db.execute(
        text("""
            SELECT 
                task_type,
                COUNT(*) AS task_count,
                SUM(input_tokens) AS total_input_tokens,
                SUM(output_tokens) AS total_output_tokens,
                SUM(cost_estimate) AS total_cost_usd,
                AVG(duration_ms) AS avg_duration_ms,
                COUNT(*) FILTER (WHERE status = 'FAILED') AS failed_count
            FROM ai_task_log
            WHERE created_at >= NOW() - MAKE_INTERVAL(days => :days)
            GROUP BY task_type
            ORDER BY total_cost_usd DESC
        """),
        {"days": days}
    )

    tasks = []
    total_cost = 0
    for row in result.all():
        cost = float(row.total_cost_usd or 0)
        total_cost += cost
        tasks.append({
            "task_type": row.task_type,
            "count": row.task_count,
            "input_tokens": row.total_input_tokens or 0,
            "output_tokens": row.total_output_tokens or 0,
            "cost_usd": round(cost, 4),
            "avg_duration_ms": int(row.avg_duration_ms or 0),
            "failed": row.failed_count,
        })

    # Embedding coverage
    coverage = {}
    for table, label in [("companies", "Yritykset"), ("procurement_notices", "Ilmoitukset"), ("public_buyers", "Ostajat")]:
        cov_result = await db.execute(
            text(f"""
                SELECT 
                    COUNT(*) AS total,
                    COUNT(embedding) AS with_embedding
                FROM {table}
            """)
        )
        row = cov_result.one()
        coverage[label] = {
            "total": row.total,
            "with_embedding": row.with_embedding,
            "coverage_pct": round(row.with_embedding / max(row.total, 1) * 100, 1),
        }

    return {
        "period_days": days,
        "tasks": tasks,
        "total_cost_usd": round(total_cost, 4),
        "embedding_coverage": coverage,
    }
