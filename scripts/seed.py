"""
DataCRM — Seed Script
Populoi tietokannan realistisella suomalaisella testidatalla.

Käyttö:
    python -m scripts.seed
    tai
    docker compose exec api python -m scripts.seed
"""

import asyncio
import random
from datetime import date, datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.models.database import (
    Base, Company, FinancialStatement, Person, CompanyRole,
    PublicBuyer, ProcurementNotice, ContractAward,
    Signal, Domain, Technology,
    BuyerSpendingCategory, BuyerTopSupplier,
    DataImport
)


import os
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://datacrm:datacrm@localhost:5432/datacrm")


# ─── Test Data ────────────────────────────────────────────────

COMPANIES_DATA = [
    {"business_id": "0116354-4", "name": "Kone Oyj", "city": "Espoo", "industry_code": "28220", "industry_label": "Hissit ja liukuportaat", "company_form": "OYJ", "employee_count": 60000, "website": "kone.com", "credit_rating": "AAA", "revenue": 1100000000000, "profit": 120000000000},
    {"business_id": "0774820-7", "name": "Wärtsilä Oyj", "city": "Helsinki", "industry_code": "28110", "industry_label": "Merenkulku ja energia", "company_form": "OYJ", "employee_count": 17500, "website": "wartsila.com", "credit_rating": "AA+", "revenue": 600000000000, "profit": 48000000000},
    {"business_id": "0490484-0", "name": "Solteq Oyj", "city": "Tampere", "industry_code": "62010", "industry_label": "IT-palvelut ja ohjelmistot", "company_form": "OYJ", "employee_count": 650, "website": "solteq.com", "credit_rating": "A-", "revenue": 6200000000, "profit": 310000000},
    {"business_id": "1710128-9", "name": "Gofore Oyj", "city": "Tampere", "industry_code": "62020", "industry_label": "Digitaalinen konsultointi", "company_form": "OYJ", "employee_count": 1400, "website": "gofore.com", "credit_rating": "A", "revenue": 15500000000, "profit": 1240000000},
    {"business_id": "0934209-0", "name": "Ponsse Oyj", "city": "Vieremä", "industry_code": "28300", "industry_label": "Metsäkoneet", "company_form": "OYJ", "employee_count": 2000, "website": "ponsse.com", "credit_rating": "AA", "revenue": 80000000000, "profit": 9600000000},
    {"business_id": "0357502-9", "name": "CGI Suomi Oy", "city": "Helsinki", "industry_code": "62010", "industry_label": "IT-palvelut", "company_form": "OY", "employee_count": 3800, "website": "cgi.com/fi", "credit_rating": "AA", "revenue": 48000000000, "profit": 3800000000},
    {"business_id": "2134827-8", "name": "Vincit Oyj", "city": "Tampere", "industry_code": "62010", "industry_label": "Ohjelmistokehitys", "company_form": "OYJ", "employee_count": 550, "website": "vincit.fi", "credit_rating": "BBB+", "revenue": 4200000000, "profit": 250000000},
    {"business_id": "0112650-2", "name": "YIT Oyj", "city": "Helsinki", "industry_code": "41200", "industry_label": "Rakentaminen", "company_form": "OYJ", "employee_count": 5200, "website": "yit.fi", "credit_rating": "A-", "revenue": 230000000000, "profit": 9200000000},
    {"business_id": "0195808-5", "name": "Terveystalo Oyj", "city": "Helsinki", "industry_code": "86210", "industry_label": "Terveydenhuoltopalvelut", "company_form": "OYJ", "employee_count": 15000, "website": "terveystalo.com", "credit_rating": "A+", "revenue": 120000000000, "profit": 8400000000},
    {"business_id": "0109606-2", "name": "Tieto Finland Oy", "city": "Espoo", "industry_code": "62010", "industry_label": "IT-palvelut", "company_form": "OY", "employee_count": 4200, "website": "tietoevry.com", "credit_rating": "AA-", "revenue": 52000000000, "profit": 4160000000},
]

BUYERS_DATA = [
    {"business_id": "0201256-6", "name": "Helsingin kaupunki", "buyer_type": "KUNTA", "region": "Uusimaa", "population": 674000, "procurement_budget": 280000000000, "sustainability_score": 82, "strategy_summary": "Hiilineutraali Helsinki 2030"},
    {"business_id": "0204819-8", "name": "Turun kaupunki", "buyer_type": "KUNTA", "region": "Varsinais-Suomi", "population": 198000, "procurement_budget": 82000000000, "sustainability_score": 75, "strategy_summary": "Resurssiviisas Turku 2029"},
    {"business_id": "0211675-2", "name": "Tampereen kaupunki", "buyer_type": "KUNTA", "region": "Pirkanmaa", "population": 252000, "procurement_budget": 110000000000, "sustainability_score": 88, "strategy_summary": "Hiilineutraali Tampere 2030"},
    {"business_id": "0187690-1", "name": "Oulun kaupunki", "buyer_type": "KUNTA", "region": "Pohjois-Pohjanmaa", "population": 212000, "procurement_budget": 68000000000, "sustainability_score": 71},
    {"business_id": "3221338-2", "name": "Pirkanmaan hyvinvointialue", "buyer_type": "HYVINVOINTIALUE", "region": "Pirkanmaa", "population": 535000, "procurement_budget": 150000000000, "sustainability_score": 76},
    {"business_id": "3308902-8", "name": "HUS-yhtymä", "buyer_type": "HYVINVOINTIALUE", "region": "Uusimaa", "population": 1700000, "procurement_budget": 220000000000, "sustainability_score": 79},
    {"business_id": "0988084-1", "name": "Hansel Oy", "buyer_type": "YHTEISHANKINTAYKSIKKO", "region": "Koko Suomi", "procurement_budget": 90000000000, "sustainability_score": 91},
    {"business_id": "1010547-1", "name": "Väylävirasto", "buyer_type": "VALTIO", "region": "Koko Suomi", "procurement_budget": 280000000000, "sustainability_score": 84},
]

NOTICES_DATA = [
    {"hilma_id": "2026-001234", "title": "Tietojärjestelmän hankinta ja ylläpito", "buyer_idx": 0, "cpv": "72000000", "cpv_label": "Tietotekniikkapalvelut", "cpv_cat": "IT", "value": 450000000, "status": "OPEN", "days_to_deadline": 30, "threshold": "EU"},
    {"hilma_id": "2026-001235", "title": "Koulukuljetusten järjestäminen 2026-2030", "buyer_idx": 1, "cpv": "60130000", "cpv_label": "Henkilöliikennepalvelut", "cpv_cat": "Kuljetus", "value": 1200000000, "status": "OPEN", "days_to_deadline": 37, "threshold": "EU"},
    {"hilma_id": "2026-001236", "title": "Toimistotarvikkeiden puitejärjestely", "buyer_idx": 6, "cpv": "30190000", "cpv_label": "Toimistokoneet ja -laitteet", "cpv_cat": "Tarvikkeet", "value": 800000000, "status": "OPEN", "days_to_deadline": 35, "threshold": "EU"},
    {"hilma_id": "2026-001237", "title": "Päivystysalueen saneeraus", "buyer_idx": 4, "cpv": "45215100", "cpv_label": "Terveydenhuoltorakennusten rakentaminen", "cpv_cat": "Rakentaminen", "value": 2500000000, "status": "OPEN", "days_to_deadline": 51, "threshold": "EU"},
    {"hilma_id": "2026-001238", "title": "Sähköbussien hankinta", "buyer_idx": 2, "cpv": "34121400", "cpv_label": "Matalalattiabussit", "cpv_cat": "Kuljetus", "value": 1800000000, "status": "OPEN", "days_to_deadline": 25, "threshold": "EU"},
    {"hilma_id": "2026-001239", "title": "Laboratoriotarvikkeet ja -reagenssit", "buyer_idx": 5, "cpv": "33696000", "cpv_label": "Reagenssit ja varjoaineet", "cpv_cat": "Terveys", "value": 650000000, "status": "OPEN", "days_to_deadline": 20, "threshold": "EU"},
    {"hilma_id": "2026-001240", "title": "Verkkosivuston uudistaminen", "buyer_idx": 3, "cpv": "72413000", "cpv_label": "WWW-sivujen suunnittelupalvelut", "cpv_cat": "IT", "value": 35000000, "status": "CLOSING", "days_to_deadline": 5, "threshold": "NATIONAL"},
    {"hilma_id": "2026-001241", "title": "Teiden talvikunnossapito 2026-2031", "buyer_idx": 7, "cpv": "90620000", "cpv_label": "Lumenaurapalvelut", "cpv_cat": "Infra", "value": 4500000000, "status": "CLOSING", "days_to_deadline": 3, "threshold": "EU"},
    {"hilma_id": "2026-001242", "title": "Työterveyspalvelut", "buyer_idx": 0, "cpv": "85147000", "cpv_label": "Yritysterveydenhuoltopalvelut", "cpv_cat": "Terveys", "value": 320000000, "status": "AWARDED", "days_to_deadline": -10, "threshold": "EU", "winner_idx": 8},
    {"hilma_id": "2026-001243", "title": "Pilvipalvelualustan hankinta", "buyer_idx": 7, "cpv": "72310000", "cpv_label": "Tietojenkäsittelypalvelut", "cpv_cat": "IT", "value": 1500000000, "status": "AWARDED", "days_to_deadline": -15, "threshold": "EU", "winner_idx": 5},
]

TECH_STACKS = {
    "0116354-4": ["SAP", "Salesforce", "Azure", "React"],
    "0774820-7": ["AWS", "Kubernetes", "Python", "Tableau"],
    "0490484-0": ["React", "Node.js", "Azure", "Kubernetes", "SAP"],
    "1710128-9": ["React", "AWS", "TypeScript", "Terraform"],
    "0357502-9": ["Java", "Azure", "SAP", "ServiceNow"],
    "2134827-8": ["React", "TypeScript", "AWS", "Flutter"],
    "0112650-2": ["SAP", "Procore", "BIM"],
}


async def seed():
    engine = create_async_engine(DATABASE_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        print("🌱 Aloitetaan datan populointi...")

        # Log import
        import_log = DataImport(source="MANUAL", import_type="SEED")
        db.add(import_log)

        # ─── Companies ─────────────────
        company_map = {}
        for cd in COMPANIES_DATA:
            c = Company(
                business_id=cd["business_id"],
                name=cd["name"],
                city=cd["city"],
                region=cd.get("region", ""),
                industry_code=cd["industry_code"],
                industry_label=cd["industry_label"],
                company_form=cd.get("company_form"),
                employee_count=cd["employee_count"],
                website=cd["website"],
                credit_rating=cd.get("credit_rating"),
                vat_registered=True,
                prepayment_register=True,
                employer_register=True,
                trade_register=True,
                status="ACTIVE",
                source="YTJ",
            )
            db.add(c)
            await db.flush()
            company_map[cd["business_id"]] = c
            print(f"  ✅ Yritys: {c.name} ({c.business_id})")

            # Financial statements (5 years)
            rev = cd["revenue"]
            pft = cd["profit"]
            for year in range(2025, 2020, -1):
                fs = FinancialStatement(
                    company_id=c.id,
                    fiscal_year=year,
                    revenue=rev,
                    net_income=pft,
                    operating_profit=int(pft * 1.1),
                    total_assets=int(rev * 1.2),
                    equity=int(rev * 0.5),
                    profit_margin=round(pft / rev * 100, 1) if rev else 0,
                    equity_ratio=round(50 + random.uniform(-10, 10), 1),
                    revenue_change_pct=round(random.uniform(-5, 15), 1),
                    source="PRH_XBRL",
                )
                db.add(fs)
                rev = int(rev * (1 - random.uniform(-0.05, 0.08)))
                pft = int(rev * random.uniform(0.03, 0.15))

            # Technologies
            if cd["business_id"] in TECH_STACKS:
                for tech in TECH_STACKS[cd["business_id"]]:
                    db.add(Technology(
                        company_id=c.id,
                        technology_name=tech,
                        category="Software",
                        confidence=round(random.uniform(80, 99), 1),
                        source="WEB_ANALYSIS",
                    ))

            # Domains
            domain = cd["website"].split("/")[0]
            db.add(Domain(company_id=c.id, domain_name=domain, source="TRAFICOM_DOMAIN"))
            if ".com" in domain:
                fi_domain = domain.replace(".com", ".fi")
                db.add(Domain(company_id=c.id, domain_name=fi_domain, source="TRAFICOM_DOMAIN"))

        # ─── Buyers ────────────────────
        buyer_list = []
        for bd in BUYERS_DATA:
            b = PublicBuyer(
                business_id=bd["business_id"],
                name=bd["name"],
                buyer_type=bd["buyer_type"],
                region=bd["region"],
                population=bd.get("population"),
                procurement_budget=bd.get("procurement_budget"),
                sustainability_score=bd.get("sustainability_score"),
                strategy_summary=bd.get("strategy_summary"),
                active_framework_agreements=random.randint(20, 120),
                expiring_contracts_12m=random.randint(5, 25),
                source="HILMA",
            )
            db.add(b)
            await db.flush()
            buyer_list.append(b)
            print(f"  🏛️  Ostaja: {b.name}")

            # Spending categories
            cats = [
                ("Sosiaali- ja terveys", random.randint(25, 35)),
                ("Rakentaminen & infra", random.randint(15, 25)),
                ("ICT-palvelut", random.randint(8, 15)),
                ("Kuljetus", random.randint(5, 12)),
                ("Koulutus", random.randint(3, 8)),
            ]
            total_pct = sum(c[1] for c in cats)
            for cat_name, pct in cats:
                amount = int((bd.get("procurement_budget", 0)) * pct / 100)
                db.add(BuyerSpendingCategory(
                    buyer_id=b.id, category=cat_name, year=2025,
                    amount=amount, percentage=round(pct / total_pct * 100, 1),
                ))

        # ─── Procurement Notices ───────
        for nd in NOTICES_DATA:
            buyer = buyer_list[nd["buyer_idx"]]
            deadline = datetime.now() + timedelta(days=nd["days_to_deadline"])
            publish = deadline - timedelta(days=random.randint(30, 60))

            n = ProcurementNotice(
                hilma_id=nd["hilma_id"],
                buyer_id=buyer.id,
                buyer_name=buyer.name,
                buyer_type=buyer.buyer_type,
                title=nd["title"],
                notice_type="CONTRACT_NOTICE",
                procedure_type="OPEN",
                status=nd["status"],
                cpv_main=nd["cpv"],
                cpv_main_label=nd["cpv_label"],
                cpv_category=nd["cpv_cat"],
                estimated_value=nd["value"],
                publish_date=publish.date(),
                deadline=deadline,
                region=buyer.region,
                threshold_type=nd.get("threshold", "EU"),
                source="HILMA",
            )
            db.add(n)
            await db.flush()
            print(f"  📋 Ilmoitus: {n.title} ({n.hilma_id})")

            # Add contract award if closed
            if "winner_idx" in nd:
                winner = COMPANIES_DATA[nd["winner_idx"]]
                winner_company = company_map.get(winner["business_id"])
                db.add(ContractAward(
                    notice_id=n.id,
                    buyer_id=buyer.id,
                    buyer_name=buyer.name,
                    supplier_company_id=winner_company.id if winner_company else None,
                    supplier_name=winner["name"],
                    supplier_business_id=winner["business_id"],
                    title=n.title,
                    contract_value=int(nd["value"] * random.uniform(0.7, 0.95)),
                    award_date=date.today() - timedelta(days=abs(nd["days_to_deadline"])),
                    cpv_main=nd["cpv"],
                    cpv_category=nd["cpv_cat"],
                    offers_received=random.randint(3, 12),
                    source="HILMA",
                ))

        # ─── Signals ──────────────────
        signal_data = [
            ("0116354-4", "NEWS", "KONE julkisti uuden hiilineutraaliusstrategian"),
            ("0116354-4", "RECRUITMENT", "12 avointa tekoälyasiantuntijan paikkaa"),
            ("1710128-9", "CONTRACT_WIN", "Gofore voitti Kelan 5M€ kehityshankkeen"),
            ("1710128-9", "RECRUITMENT", "25 uutta konsulttia haettavana"),
            ("0774820-7", "CONTRACT_WIN", "250M€ LNG-voimalaitos Myanmar"),
            ("0357502-9", "CONTRACT_WIN", "Verohallinnon tietojärjestelmäsopimus"),
            ("0112650-2", "NEWS", "YIT aloittaa 200M€ asuinaluekehityksen Espoossa"),
        ]
        for bid, stype, desc in signal_data:
            c = company_map.get(bid)
            if c:
                db.add(Signal(
                    company_id=c.id,
                    signal_type=stype,
                    title=desc,
                    description=desc,
                    event_date=date.today() - timedelta(days=random.randint(0, 20)),
                    source="NEWS_SCRAPE",
                ))

        # ─── Top suppliers per buyer ──
        for buyer in buyer_list:
            for i, cd in enumerate(random.sample(COMPANIES_DATA, min(5, len(COMPANIES_DATA)))):
                c = company_map.get(cd["business_id"])
                if c:
                    db.add(BuyerTopSupplier(
                        buyer_id=buyer.id,
                        supplier_company_id=c.id,
                        supplier_name=cd["name"],
                        year=2025,
                        total_value=random.randint(5000000, 80000000) * 100,
                        contract_count=random.randint(2, 25),
                    ))

        # Finalize import log
        import_log.status = "COMPLETED"
        import_log.completed_at = datetime.now()
        import_log.records_created = (
            len(COMPANIES_DATA) + len(BUYERS_DATA) + len(NOTICES_DATA)
        )

        await db.commit()
        print(f"\n✨ Valmis! Populoitu:")
        print(f"   {len(COMPANIES_DATA)} yritystä + tilinpäätökset")
        print(f"   {len(BUYERS_DATA)} hankintayksikköä + kategoriat")
        print(f"   {len(NOTICES_DATA)} hankintailmoitusta")
        print(f"   {len(signal_data)} signaalia")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
