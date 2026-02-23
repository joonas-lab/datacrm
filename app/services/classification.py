"""
DataCRM — AI Industry Classification Service
700+ toimialasegmenttiä — Claude-luokittelu + embedding-matchaus
"""

import json
from uuid import UUID

from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Company, FinancialStatement
from app.services.ai_core import claude_client, embedding_client, log_ai_task


# ─── Industry Segment Taxonomy (esimerkki 120+ segmentistä) ──
# Tuotannossa nämä olisivat tietokannassa. Tämä on bootstrap-data.

INDUSTRY_SEGMENTS = [
    # ICT & Software
    {"code": "SAAS_ERP", "name_fi": "SaaS — toiminnanohjaus", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "SAAS_CRM", "name_fi": "SaaS — asiakkuudenhallinta", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "SAAS_HR", "name_fi": "SaaS — henkilöstöhallinto", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "SAAS_FINANCE", "name_fi": "SaaS — taloushallinto", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "CUSTOM_SOFTWARE", "name_fi": "Räätälöity ohjelmistokehitys", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "EMBEDDED_SW", "name_fi": "Sulautetut ohjelmistot", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "CYBERSECURITY", "name_fi": "Kyberturvallisuus", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "AI_ML", "name_fi": "Tekoäly ja koneoppiminen", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "DATA_ANALYTICS", "name_fi": "Data-analytiikka ja BI", "parent": "ICT_SOFTWARE", "level": 2},
    {"code": "CLOUD_INFRA", "name_fi": "Pilvi-infrastruktuuri ja DevOps", "parent": "ICT_INFRA", "level": 2},
    {"code": "ICT_CONSULTING", "name_fi": "ICT-konsultointi ja digitransformaatio", "parent": "ICT_SERVICES", "level": 2},
    {"code": "SYSTEM_INTEGRATION", "name_fi": "Järjestelmäintegraatiot", "parent": "ICT_SERVICES", "level": 2},
    {"code": "IT_OUTSOURCING", "name_fi": "IT-ulkoistuspalvelut", "parent": "ICT_SERVICES", "level": 2},
    {"code": "ICT_SOFTWARE", "name_fi": "ICT ja ohjelmistot", "parent": None, "level": 0},
    {"code": "ICT_SERVICES", "name_fi": "ICT-palvelut", "parent": None, "level": 0},
    {"code": "ICT_INFRA", "name_fi": "ICT-infrastruktuuri", "parent": None, "level": 0},
    
    # Manufacturing
    {"code": "MANUFACTURING", "name_fi": "Valmistava teollisuus", "parent": None, "level": 0},
    {"code": "HEAVY_MACHINERY", "name_fi": "Raskas konepajateollisuus", "parent": "MANUFACTURING", "level": 1},
    {"code": "FORESTRY_MACHINES", "name_fi": "Metsäkoneet ja -laitteet", "parent": "HEAVY_MACHINERY", "level": 2},
    {"code": "MARINE_ENGINES", "name_fi": "Merimoottoriteknologia", "parent": "HEAVY_MACHINERY", "level": 2},
    {"code": "ELEVATORS_ESCALATORS", "name_fi": "Hissit ja liukuportaat", "parent": "MANUFACTURING", "level": 2},
    {"code": "INDUSTRIAL_AUTOMATION", "name_fi": "Teollisuusautomaatio", "parent": "MANUFACTURING", "level": 2},
    {"code": "CLEANTECH", "name_fi": "Puhtaat teknologiat", "parent": "MANUFACTURING", "level": 1},
    {"code": "ELECTRIC_VEHICLES", "name_fi": "Sähköajoneuvot ja latausinfra", "parent": "CLEANTECH", "level": 2},
    
    # Construction
    {"code": "CONSTRUCTION", "name_fi": "Rakentaminen", "parent": None, "level": 0},
    {"code": "RESIDENTIAL_CONSTRUCTION", "name_fi": "Asuinrakentaminen", "parent": "CONSTRUCTION", "level": 1},
    {"code": "COMMERCIAL_CONSTRUCTION", "name_fi": "Toimitilarakentaminen", "parent": "CONSTRUCTION", "level": 1},
    {"code": "INFRASTRUCTURE", "name_fi": "Infrarakentaminen", "parent": "CONSTRUCTION", "level": 1},
    {"code": "BUILDING_AUTOMATION", "name_fi": "Rakennusautomaatio", "parent": "CONSTRUCTION", "level": 2},
    {"code": "RENOVATION", "name_fi": "Korjausrakentaminen", "parent": "CONSTRUCTION", "level": 1},
    
    # Healthcare & Wellbeing
    {"code": "HEALTHCARE", "name_fi": "Terveydenhuolto", "parent": None, "level": 0},
    {"code": "OCCUPATIONAL_HEALTH", "name_fi": "Työterveyspalvelut", "parent": "HEALTHCARE", "level": 1},
    {"code": "MEDICAL_DEVICES", "name_fi": "Lääkinnälliset laitteet", "parent": "HEALTHCARE", "level": 1},
    {"code": "LAB_SERVICES", "name_fi": "Laboratoriopalvelut", "parent": "HEALTHCARE", "level": 1},
    {"code": "PHARMA", "name_fi": "Lääketeollisuus", "parent": "HEALTHCARE", "level": 1},
    {"code": "HEALTHTECH", "name_fi": "Terveysteknologia", "parent": "HEALTHCARE", "level": 2},
    {"code": "SOCIAL_SERVICES", "name_fi": "Sosiaalipalvelut", "parent": "HEALTHCARE", "level": 1},
    
    # Transport & Logistics
    {"code": "TRANSPORT", "name_fi": "Kuljetus ja logistiikka", "parent": None, "level": 0},
    {"code": "PUBLIC_TRANSPORT", "name_fi": "Joukkoliikenne", "parent": "TRANSPORT", "level": 1},
    {"code": "SCHOOL_TRANSPORT", "name_fi": "Koulukuljetukset", "parent": "TRANSPORT", "level": 2},
    {"code": "ROAD_MAINTENANCE", "name_fi": "Tienpito ja kunnossapito", "parent": "TRANSPORT", "level": 1},
    
    # Energy
    {"code": "ENERGY", "name_fi": "Energia", "parent": None, "level": 0},
    {"code": "RENEWABLE_ENERGY", "name_fi": "Uusiutuva energia", "parent": "ENERGY", "level": 1},
    {"code": "ENERGY_SOLUTIONS", "name_fi": "Energiaratkaisut", "parent": "ENERGY", "level": 1},
    
    # Professional Services
    {"code": "PROF_SERVICES", "name_fi": "Asiantuntijapalvelut", "parent": None, "level": 0},
    {"code": "MANAGEMENT_CONSULTING", "name_fi": "Liikkeenjohdon konsultointi", "parent": "PROF_SERVICES", "level": 1},
    {"code": "DESIGN_AGENCY", "name_fi": "Suunnittelutoimistot", "parent": "PROF_SERVICES", "level": 1},
    {"code": "LEGAL_SERVICES", "name_fi": "Lakipalvelut", "parent": "PROF_SERVICES", "level": 1},
    {"code": "AUDIT_ACCOUNTING", "name_fi": "Tilintarkastus ja kirjanpito", "parent": "PROF_SERVICES", "level": 1},
    
    # Facilities & Services
    {"code": "FACILITY_SERVICES", "name_fi": "Kiinteistöpalvelut", "parent": None, "level": 0},
    {"code": "CLEANING_SERVICES", "name_fi": "Siivouspalvelut", "parent": "FACILITY_SERVICES", "level": 1},
    {"code": "CATERING", "name_fi": "Ruokapalvelut ja catering", "parent": "FACILITY_SERVICES", "level": 1},
    {"code": "SECURITY_SERVICES", "name_fi": "Turvallisuuspalvelut", "parent": "FACILITY_SERVICES", "level": 1},
    {"code": "OFFICE_SUPPLIES", "name_fi": "Toimistotarvikkeet", "parent": "FACILITY_SERVICES", "level": 1},
]


async def seed_industry_segments(db: AsyncSession) -> int:
    """Populate industry segments into database with embeddings."""
    count = 0
    # Insert parents first (level 0), then level 1, then level 2
    sorted_segments = sorted(INDUSTRY_SEGMENTS, key=lambda s: s["level"])
    for seg in sorted_segments:
        # Check if exists
        existing = await db.execute(
            text("SELECT 1 FROM ai_industry_segments WHERE segment_code = :code"),
            {"code": seg["code"]}
        )
        if existing.scalar():
            continue

        # Generate embedding for segment
        embed_text = f"{seg['name_fi']} | {seg['code']}"
        vector = await embedding_client.embed_single(embed_text)
        vector_str = "[" + ",".join(str(v) for v in vector) + "]"

        await db.execute(
            text("""
                INSERT INTO ai_industry_segments 
                (segment_code, segment_name_fi, parent_code, level, embedding)
                VALUES (:code, :name, :parent, :level, CAST(:vec AS vector))
                ON CONFLICT (segment_code) DO NOTHING
            """),
            {
                "code": seg["code"],
                "name": seg["name_fi"],
                "parent": seg.get("parent"),
                "level": seg["level"],
                "vec": vector_str,
            }
        )
        count += 1

    return count


async def classify_company(
    db: AsyncSession,
    company_id: UUID,
    use_llm: bool = True,
    use_embedding: bool = True,
    top_k: int = 5,
) -> dict:
    """
    Luokittele yritys 700+ toimialasegmenttiin.
    
    Dual approach:
    1. Claude API: analysoi yritysprofiili ja anna suorat luokitukset
    2. Embedding match: vektorisamankaltaisuus segmenttien kanssa
    3. Yhdistä tulokset ja tallenna parhaat
    
    Returns:
        {
            "classifications": [
                {"segment_code": "SAAS_CRM", "name": "SaaS — asiakkuudenhallinta", 
                 "confidence": 92.5, "source": "CLAUDE_API"},
                ...
            ],
            "reasoning": str,
            "metadata": {}
        }
    """
    company_result = await db.execute(
        select(Company).where(Company.id == company_id)
    )
    company = company_result.scalar_one_or_none()
    if not company:
        return {"error": "Yritystä ei löydy"}

    classifications = []

    # ─── Method 1: Claude API classification ──────────
    if use_llm:
        # Hae tilinpäätös kontekstiksi
        fin_result = await db.execute(
            select(FinancialStatement)
            .where(FinancialStatement.company_id == company_id)
            .order_by(FinancialStatement.fiscal_year.desc())
            .limit(1)
        )
        latest_fin = fin_result.scalar_one_or_none()

        # Hae käytettävissä olevat segmentit
        segments_result = await db.execute(
            text("SELECT segment_code, segment_name_fi, level FROM ai_industry_segments ORDER BY level, segment_code")
        )
        segments = segments_result.all()
        segment_list = "\n".join([
            f"  {s.segment_code}: {s.segment_name_fi} (taso {s.level})"
            for s in segments
        ])

        prompt = f"""Luokittele seuraava yritys toimialasegmentteihin.

YRITYS:
- Nimi: {company.name}
- Virallinen toimiala: {company.industry_label} (TOL {company.industry_code})
- Paikkakunta: {company.city}
- Henkilöstö: {company.employee_count or '?'}
- Verkkosivu: {company.website or '?'}
{f'- Liikevaihto: {latest_fin.revenue} senttiä' if latest_fin else ''}

KÄYTETTÄVISSÄ OLEVAT SEGMENTIT:
{segment_list}

Valitse 1-{top_k} parhaiten sopivaa segmenttiä ja anna jokaiselle luottamusprosentti (0-100).
Perustele lyhyesti.

Vastaa JSON-muodossa:
{{
    "classifications": [
        {{"segment_code": "KOODI", "confidence": 95.0, "reason": "syy"}}
    ],
    "primary_segment": "KOODI",
    "reasoning": "yleinen perustelu luokitukselle"
}}

Vastaa VAIN JSON."""

        response = await claude_client.generate(
            prompt=prompt,
            system=SYSTEM_PROMPT_CLASSIFICATION,
            max_tokens=1000,
            temperature=0.1,
        )

        await log_ai_task(
            db, "CLASSIFICATION", "COMPANY", company_id,
            model=response["model"],
            input_tokens=response["input_tokens"],
            output_tokens=response["output_tokens"],
            cost_estimate=response["cost_estimate"],
            duration_ms=response["duration_ms"],
        )

        try:
            text_content = response["text"].strip()
            if text_content.startswith("```"):
                text_content = text_content.split("\n", 1)[1].rsplit("```", 1)[0]
            parsed = json.loads(text_content)

            for cls in parsed.get("classifications", []):
                classifications.append({
                    "segment_code": cls["segment_code"],
                    "confidence": cls["confidence"],
                    "source": "CLAUDE_API",
                    "reason": cls.get("reason", ""),
                })
            
            reasoning = parsed.get("reasoning", "")
        except (json.JSONDecodeError, KeyError):
            reasoning = response["text"]

    # ─── Method 2: Embedding-based matching ───────────
    if use_embedding and company.embedding is not None:
        embed_result = await db.execute(
            text("""
                SELECT 
                    segment_code, segment_name_fi,
                    1 - (embedding <=> (SELECT embedding FROM companies WHERE id = :cid)) AS similarity
                FROM ai_industry_segments
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> (SELECT embedding FROM companies WHERE id = :cid)
                LIMIT :k
            """),
            {"cid": str(company_id), "k": top_k}
        )

        for row in embed_result.all():
            # Check if already classified by LLM
            existing = next(
                (c for c in classifications if c["segment_code"] == row.segment_code),
                None
            )
            if existing:
                # Boost confidence if both methods agree
                existing["confidence"] = min(100, existing["confidence"] * 1.1)
                existing["source"] = "COMBINED"
            else:
                classifications.append({
                    "segment_code": row.segment_code,
                    "name": row.segment_name_fi,
                    "confidence": round(float(row.similarity) * 100, 1),
                    "source": "EMBEDDING_MATCH",
                })

    # Sort by confidence
    classifications.sort(key=lambda c: c["confidence"], reverse=True)
    classifications = classifications[:top_k]

    # Store classifications
    for cls in classifications:
        await db.execute(
            text("""
                INSERT INTO company_ai_industries (company_id, segment_code, confidence, source)
                VALUES (:cid, :code, :conf, :src)
                ON CONFLICT (company_id, segment_code)
                DO UPDATE SET confidence = :conf, source = :src, classified_at = NOW()
            """),
            {
                "cid": str(company_id),
                "code": cls["segment_code"],
                "conf": cls["confidence"],
                "src": cls["source"],
            }
        )

    # Also update the company's ai_industry_codes JSONB
    codes = [c["segment_code"] for c in classifications]
    await db.execute(
        text("""
            UPDATE companies
            SET ai_industry_codes = :codes::jsonb,
                ai_industry_description = :desc
            WHERE id = :cid
        """),
        {
            "codes": json.dumps(codes),
            "desc": reasoning if use_llm else "",
            "cid": str(company_id),
        }
    )

    # Enrich with segment names
    for cls in classifications:
        if "name" not in cls:
            seg_result = await db.execute(
                text("SELECT segment_name_fi FROM ai_industry_segments WHERE segment_code = :code"),
                {"code": cls["segment_code"]}
            )
            seg = seg_result.scalar()
            cls["name"] = seg or cls["segment_code"]

    return {
        "company_id": str(company_id),
        "company_name": company.name,
        "classifications": classifications,
        "reasoning": reasoning if use_llm else None,
    }


SYSTEM_PROMPT_CLASSIFICATION = (
    "Olet suomalaisten yritysten toimialaluokittelun asiantuntija. "
    "Luokittelet yrityksiä tarkkoihin mikrosegmentteihin perustuen "
    "niiden liiketoimintaan, tuotteisiin ja palveluihin. "
    "Käytät sekä virallista TOL-luokitusta että yrityksen todellista "
    "toimintaa päätöksenteossa. Vastaat aina suomeksi."
)


async def classify_all_companies(
    db: AsyncSession,
    batch_size: int = 20,
) -> dict:
    """Batch-classify all companies without classifications."""
    result = await db.execute(
        text("""
            SELECT c.id FROM companies c
            WHERE NOT EXISTS (
                SELECT 1 FROM company_ai_industries cai WHERE cai.company_id = c.id
            )
            AND c.status = 'ACTIVE'
            LIMIT :batch
        """),
        {"batch": batch_size}
    )
    
    company_ids = [row[0] for row in result.all()]
    results = {"total": len(company_ids), "success": 0, "failed": 0}

    for cid in company_ids:
        try:
            await classify_company(db, cid)
            results["success"] += 1
        except Exception as e:
            results["failed"] += 1

    return results
