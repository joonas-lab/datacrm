"""
DataCRM — AI Summarization Service
Claude-pohjaiset tiivistelmät: hankintailmoitukset, yritykset, ostajat
"""

import json
from uuid import UUID

from sqlalchemy import select, text, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    Company, ProcurementNotice, PublicBuyer,
    FinancialStatement, ContractAward
)
from app.services.ai_core import claude_client, log_ai_task


SYSTEM_PROMPT = (
    "Olet suomalaisten julkisten hankintojen ja yritystiedon asiantuntija. "
    "Vastaat aina suomeksi. Olet tiivis ja faktapohjainen. "
    "Käytät ammattikieltä mutta selkeästi."
)


async def summarize_notice(
    db: AsyncSession,
    notice_id: UUID,
) -> dict:
    """
    Generoi hankintailmoituksesta rakenteinen tiivistelmä.
    
    Returns:
        {
            "summary": str,           — 2-4 lauseen tiivistelmä
            "key_requirements": [],    — Tärkeimmät vaatimukset
            "keywords": [],            — Avainsanat (5-10 kpl)
            "suitable_industries": [], — Sopivat toimialat
            "complexity": str,         — "matala" / "keskitaso" / "korkea"
            "metadata": {}             — Token/kustannustiedot
        }
    """
    result = await db.execute(
        select(ProcurementNotice).where(ProcurementNotice.id == notice_id)
    )
    notice = result.scalar_one_or_none()
    if not notice:
        return {"error": "Ilmoitusta ei löydy"}

    prompt = f"""Analysoi seuraava julkinen hankintailmoitus ja tuota rakenteinen tiivistelmä.

HANKINTAILMOITUS:
- Otsikko: {notice.title}
- Ostaja: {notice.buyer_name} ({notice.buyer_type or ''})
- CPV-koodi: {notice.cpv_main} — {notice.cpv_main_label or ''}
- Ennakoitu arvo: {notice.estimated_value or 'ei ilmoitettu'} senttiä
- Alue: {notice.region or 'ei ilmoitettu'}
- Menettely: {notice.procedure_type or 'avoin'}
- Kynnysarvo: {notice.threshold_type or 'EU'}
- Kuvaus: {notice.description or 'Ei kuvausta saatavilla.'}

Vastaa JSON-muodossa:
{{
    "summary": "2-4 lauseen tiivistelmä hankinnasta",
    "key_requirements": ["vaatimus 1", "vaatimus 2", ...],
    "keywords": ["avainsana1", "avainsana2", ...],
    "suitable_industries": ["toimiala 1", "toimiala 2", ...],
    "complexity": "matala | keskitaso | korkea"
}}

Vastaa VAIN JSON, ei muuta tekstiä."""

    response = await claude_client.generate(
        prompt=prompt,
        system=SYSTEM_PROMPT,
        max_tokens=1000,
        temperature=0.2,
    )

    # Log
    await log_ai_task(
        db, "SUMMARY", "NOTICE", notice_id,
        model=response["model"],
        input_tokens=response["input_tokens"],
        output_tokens=response["output_tokens"],
        cost_estimate=response["cost_estimate"],
        duration_ms=response["duration_ms"],
    )

    # Parse and store
    try:
        text_content = response["text"].strip()
        if text_content.startswith("```"):
            text_content = text_content.split("\n", 1)[1].rsplit("```", 1)[0]
        parsed = json.loads(text_content)

        # Store to database
        await db.execute(
            text("""
                UPDATE procurement_notices
                SET ai_summary = :summary,
                    ai_keywords = :keywords::jsonb
                WHERE id = :nid
            """),
            {
                "summary": parsed.get("summary", ""),
                "keywords": json.dumps(parsed.get("keywords", [])),
                "nid": str(notice_id),
            }
        )

        return {
            **parsed,
            "metadata": {
                "model": response["model"],
                "input_tokens": response["input_tokens"],
                "output_tokens": response["output_tokens"],
                "cost_usd": response["cost_estimate"],
                "duration_ms": response["duration_ms"],
            }
        }
    except json.JSONDecodeError:
        return {
            "summary": response["text"],
            "key_requirements": [],
            "keywords": [],
            "suitable_industries": [],
            "complexity": "keskitaso",
            "metadata": {"model": response["model"], "raw": True},
        }


async def summarize_company(
    db: AsyncSession,
    company_id: UUID,
) -> dict:
    """
    Generoi yritysprofiilista älykäs yhteenveto.
    Sisältää markkinapositioanalyysin ja julkisten hankintojen historian.
    """
    company_result = await db.execute(
        select(Company).where(Company.id == company_id)
    )
    company = company_result.scalar_one_or_none()
    if not company:
        return {"error": "Yritystä ei löydy"}

    # Hae viimeisimmät tilinpäätökset
    fin_result = await db.execute(
        select(FinancialStatement)
        .where(FinancialStatement.company_id == company_id)
        .order_by(desc(FinancialStatement.fiscal_year))
        .limit(3)
    )
    financials = fin_result.scalars().all()

    # Hae sopimukset
    from sqlalchemy import func
    awards_result = await db.execute(
        select(
            func.count(ContractAward.id),
            func.coalesce(func.sum(ContractAward.contract_value), 0)
        )
        .where(ContractAward.supplier_company_id == company_id)
    )
    award_count, award_value = awards_result.one()

    fin_text = ""
    for fs in financials:
        fin_text += (
            f"  {fs.fiscal_year}: liikevaihto {fs.revenue} senttiä, "
            f"tulos {fs.net_income} senttiä, tulosprosentti {fs.profit_margin}%\n"
        )

    prompt = f"""Analysoi seuraava yritys ja tuota liiketoiminta-analyysi.

YRITYS:
- Nimi: {company.name}
- Y-tunnus: {company.business_id}
- Toimiala: {company.industry_label} (TOL {company.industry_code})
- Paikkakunta: {company.city}
- Henkilöstö: {company.employee_count or 'ei tiedossa'}
- Luottoluokitus: {company.credit_rating or 'ei tiedossa'}

TILINPÄÄTÖKSET:
{fin_text or 'Ei tilinpäätöstietoja.'}

JULKISET HANKINNAT:
- Voitettuja sopimuksia: {award_count}
- Sopimusten yhteisarvo: {award_value} senttiä

Vastaa JSON-muodossa:
{{
    "summary": "3-5 lauseen yritysanalyysi",
    "market_position": "vahvuusarvio markkinoilla",
    "financial_health": "taloudellinen tila-arvio",
    "public_sector_profile": "julkisen sektorin asiakkuusprofiili",
    "strengths": ["vahvuus 1", "vahvuus 2"],
    "risks": ["riski 1"],
    "procurement_potential": "matala | keskitaso | korkea"
}}

Vastaa VAIN JSON."""

    response = await claude_client.generate(
        prompt=prompt,
        system=SYSTEM_PROMPT,
        max_tokens=1200,
        temperature=0.3,
    )

    await log_ai_task(
        db, "SUMMARY", "COMPANY", company_id,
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

        # Store summary
        await db.execute(
            text("""
                UPDATE companies SET ai_summary = :summary WHERE id = :cid
            """),
            {"summary": parsed.get("summary", ""), "cid": str(company_id)}
        )

        return {
            **parsed,
            "metadata": {
                "model": response["model"],
                "tokens": response["input_tokens"] + response["output_tokens"],
                "cost_usd": response["cost_estimate"],
            }
        }
    except json.JSONDecodeError:
        return {"summary": response["text"], "metadata": {"raw": True}}


async def summarize_buyer_profile(
    db: AsyncSession,
    buyer_id: UUID,
) -> dict:
    """
    Generoi hankintayksikön strateginen profiilianalyysi.
    Sisältää hankintakäyttäytymisen, painopisteet ja myyntimahdollisuudet.
    """
    buyer_result = await db.execute(
        select(PublicBuyer).where(PublicBuyer.id == buyer_id)
    )
    buyer = buyer_result.scalar_one_or_none()
    if not buyer:
        return {"error": "Hankintayksikköä ei löydy"}

    # Hae aktiiviset hankinnat
    notices_result = await db.execute(
        select(ProcurementNotice)
        .where(
            ProcurementNotice.buyer_id == buyer_id,
            ProcurementNotice.status.in_(["OPEN", "CLOSING"])
        )
        .limit(10)
    )
    active_notices = notices_result.scalars().all()

    notices_text = "\n".join([
        f"  - {n.title} ({n.cpv_category}, {n.estimated_value} senttiä)"
        for n in active_notices
    ]) or "Ei avoimia hankintoja."

    prompt = f"""Analysoi seuraavan julkisen hankintayksikön profiili.

HANKINTAYKSIKKÖ:
- Nimi: {buyer.name}
- Tyyppi: {buyer.buyer_type}
- Alue: {buyer.region}
- Väestö: {buyer.population or 'N/A'}
- Hankintabudjetti: {buyer.procurement_budget or 'ei tiedossa'} senttiä
- Puitesopimuksia: {buyer.active_framework_agreements}
- Vanhenevat sopimukset (12kk): {buyer.expiring_contracts_12m}
- Kestävyyspistemäärä: {buyer.sustainability_score}/100
- Strategia: {buyer.strategy_summary or 'ei tiedossa'}

AVOIMET HANKINNAT:
{notices_text}

Vastaa JSON-muodossa:
{{
    "profile_summary": "3-4 lauseen profiilianalyysi",
    "procurement_priorities": ["painopiste 1", "painopiste 2"],
    "sales_opportunities": ["mahdollisuus 1", "mahdollisuus 2"],
    "upcoming_needs": ["tuleva tarve 1"],
    "approach_recommendation": "suositus lähestymistavaksi"
}}

Vastaa VAIN JSON."""

    response = await claude_client.generate(
        prompt=prompt,
        system=SYSTEM_PROMPT,
        max_tokens=1000,
        temperature=0.3,
    )

    await log_ai_task(
        db, "SUMMARY", "BUYER", buyer_id,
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
        return json.loads(text_content)
    except json.JSONDecodeError:
        return {"profile_summary": response["text"]}
