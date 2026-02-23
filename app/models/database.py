"""
DataCRM — SQLAlchemy ORM Models
Yritystieto & Julkiset Hankinnat
"""

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean, BigInteger, Column, Date, DateTime, Enum, ForeignKey,
    Index, Integer, Numeric, String, Text, UniqueConstraint, CheckConstraint
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


# ─── Enums ────────────────────────────────────────────────────

class CompanyForm(str, enum.Enum):
    OY = "OY"
    OYJ = "OYJ"
    KY = "KY"
    AY = "AY"
    OK = "OK"
    TMI = "TMI"
    SAA = "SÄÄ"
    RY = "RY"
    VOJ = "VOJ"
    KL = "KL"
    MUU = "MUU"

class BuyerType(str, enum.Enum):
    KUNTA = "KUNTA"
    VALTIO = "VALTIO"
    HYVINVOINTIALUE = "HYVINVOINTIALUE"
    YHTEISHANKINTAYKSIKKO = "YHTEISHANKINTAYKSIKKO"
    SEURAKUNTA = "SEURAKUNTA"
    MUU_JULKINEN = "MUU_JULKINEN"

class ProcurementStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    OPEN = "OPEN"
    CLOSING = "CLOSING"
    CLOSED = "CLOSED"
    EVALUATION = "EVALUATION"
    AWARDED = "AWARDED"
    CANCELLED = "CANCELLED"

class ProcurementProcedure(str, enum.Enum):
    OPEN = "OPEN"
    RESTRICTED = "RESTRICTED"
    NEGOTIATED = "NEGOTIATED"
    COMPETITIVE_DIALOGUE = "COMPETITIVE_DIALOGUE"
    INNOVATION = "INNOVATION"
    DIRECT = "DIRECT"
    FRAMEWORK = "FRAMEWORK"
    DPS = "DPS"

class NoticeType(str, enum.Enum):
    PRIOR_INFORMATION = "PRIOR_INFORMATION"
    CONTRACT_NOTICE = "CONTRACT_NOTICE"
    CONTRACT_AWARD = "CONTRACT_AWARD"
    DESIGN_CONTEST = "DESIGN_CONTEST"
    VOLUNTARY_EX_ANTE = "VOLUNTARY_EX_ANTE"
    MODIFICATION = "MODIFICATION"
    CONCESSION = "CONCESSION"

class SignalType(str, enum.Enum):
    NEWS = "NEWS"
    RECRUITMENT = "RECRUITMENT"
    CONTRACT_WIN = "CONTRACT_WIN"
    FINANCIAL_CHANGE = "FINANCIAL_CHANGE"
    MANAGEMENT_CHANGE = "MANAGEMENT_CHANGE"
    NAME_CHANGE = "NAME_CHANGE"
    ADDRESS_CHANGE = "ADDRESS_CHANGE"
    REGISTRATION = "REGISTRATION"
    FUNDING = "FUNDING"
    MERGER = "MERGER"
    BANKRUPTCY = "BANKRUPTCY"
    PATENT = "PATENT"
    TRADEMARK = "TRADEMARK"

class DataSource(str, enum.Enum):
    YTJ = "YTJ"
    PRH_XBRL = "PRH_XBRL"
    PRH_VIRRE = "PRH_VIRRE"
    HILMA = "HILMA"
    TED = "TED"
    VEROHALLINTO = "VEROHALLINTO"
    TRAFICOM_DOMAIN = "TRAFICOM_DOMAIN"
    TRAFICOM_VEHICLE = "TRAFICOM_VEHICLE"
    TILASTOKESKUS = "TILASTOKESKUS"
    DVV = "DVV"
    HANDATA = "HANDATA"
    ASIAKASTIETO = "ASIAKASTIETO"
    WEB_ANALYSIS = "WEB_ANALYSIS"
    NEWS_SCRAPE = "NEWS_SCRAPE"
    MANUAL = "MANUAL"


# ─── 1. Companies ─────────────────────────────────────────────

class Company(Base):
    __tablename__ = "companies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    business_id = Column(String(11), unique=True, nullable=False, index=True)
    name = Column(String(500), nullable=False)
    trade_names = Column(JSONB, default=[])
    company_form = Column(Enum('OY','OYJ','KY','AY','OK','TMI','SÄÄ','RY','VOJ','KL','MUU', name='company_form', create_type=False))
    industry_code = Column(String(10), index=True)
    industry_label = Column(String(500))
    ai_industry_codes = Column(JSONB, default=[])

    # Location
    street_address = Column(String(500))
    postal_code = Column(String(10))
    city = Column(String(200), index=True)
    municipality_code = Column(String(5))
    region = Column(String(200))
    country = Column(String(3), default="FI")
    latitude = Column(Numeric(10, 7))
    longitude = Column(Numeric(10, 7))

    # Contact
    phone = Column(String(50))
    email = Column(String(300))
    website = Column(String(500))

    # Registry
    registration_date = Column(Date)
    deregistration_date = Column(Date)
    vat_registered = Column(Boolean, default=False)
    prepayment_register = Column(Boolean, default=False)
    employer_register = Column(Boolean, default=False)
    trade_register = Column(Boolean, default=False)

    # Additional
    employee_count = Column(Integer)
    employee_count_range = Column(String(20))
    founded_date = Column(Date)
    status = Column(String(50), default="ACTIVE", index=True)

    # Credit
    credit_rating = Column(String(10))
    credit_score = Column(Integer)
    payment_defaults = Column(Integer, default=0)

    # Meta
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="YTJ")
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_synced_at = Column(DateTime(timezone=True))

    # AI/Embedding fields
    embedding = Column(Vector(1024))
    embedding_text = Column(Text)
    embedding_updated_at = Column(DateTime(timezone=True))
    ai_summary = Column(Text)
    ai_industry_description = Column(Text)

    # Relationships
    financial_statements = relationship("FinancialStatement", back_populates="company", order_by="desc(FinancialStatement.fiscal_year)")
    roles = relationship("CompanyRole", back_populates="company")
    domains = relationship("Domain", back_populates="company")
    technologies = relationship("Technology", back_populates="company")
    ip_rights = relationship("IPRight", back_populates="company")
    signals = relationship("Signal", back_populates="company", foreign_keys="Signal.company_id")
    contract_awards = relationship("ContractAward", back_populates="supplier", foreign_keys="ContractAward.supplier_company_id")


# ─── 2. Financial Statements ─────────────────────────────────

class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    __table_args__ = (UniqueConstraint("company_id", "fiscal_year"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    fiscal_year = Column(Integer, nullable=False, index=True)
    fiscal_year_start = Column(Date)
    fiscal_year_end = Column(Date)

    revenue = Column(BigInteger)
    operating_profit = Column(BigInteger)
    profit_before_tax = Column(BigInteger)
    net_income = Column(BigInteger)

    total_assets = Column(BigInteger)
    equity = Column(BigInteger)
    total_liabilities = Column(BigInteger)

    profit_margin = Column(Numeric(8, 2))
    equity_ratio = Column(Numeric(8, 2))
    current_ratio = Column(Numeric(8, 2))
    roe = Column(Numeric(8, 2))
    debt_to_equity = Column(Numeric(8, 2))
    revenue_change_pct = Column(Numeric(8, 2))

    taxable_income = Column(BigInteger)
    corporate_tax_paid = Column(BigInteger)

    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="PRH_XBRL")
    xbrl_filing_id = Column(String(100))
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("Company", back_populates="financial_statements")


# ─── 3. People ────────────────────────────────────────────────

class Person(Base):
    __tablename__ = "people"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    first_name = Column(String(200))
    last_name = Column(String(200))
    full_name = Column(String(500), nullable=False)
    email = Column(String(300))
    phone = Column(String(50))
    linkedin_url = Column(String(500))

    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="YTJ")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    roles = relationship("CompanyRole", back_populates="person")


class CompanyRole(Base):
    __tablename__ = "company_roles"
    __table_args__ = (UniqueConstraint("company_id", "person_id", "role", "start_date"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    person_id = Column(UUID(as_uuid=True), ForeignKey("people.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(200), nullable=False)
    role_type = Column(String(50))
    start_date = Column(Date)
    end_date = Column(Date)
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="YTJ")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("Company", back_populates="roles")
    person = relationship("Person", back_populates="roles")


# ─── 4. Ownership ─────────────────────────────────────────────

class Ownership(Base):
    __tablename__ = "ownership"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"))
    owner_person_id = Column(UUID(as_uuid=True), ForeignKey("people.id"))
    owner_name = Column(String(500))
    ownership_pct = Column(Numeric(8, 4))
    share_count = Column(BigInteger)
    beneficial_owner = Column(Boolean, default=False)
    relationship_type = Column(String(50))
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="YTJ")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ─── 5. Public Buyers ─────────────────────────────────────────

class PublicBuyer(Base):
    __tablename__ = "public_buyers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    business_id = Column(String(11), unique=True)
    name = Column(String(500), nullable=False)
    buyer_type = Column(Enum('KUNTA','VALTIO','HYVINVOINTIALUE','YHTEISHANKINTAYKSIKKO','SEURAKUNTA','MUU_JULKINEN', name='buyer_type', create_type=False), nullable=False)

    region = Column(String(200), index=True)
    municipality_code = Column(String(5))
    street_address = Column(String(500))
    postal_code = Column(String(10))
    city = Column(String(200))

    population = Column(Integer)
    total_budget = Column(BigInteger)
    procurement_budget = Column(BigInteger)
    employee_count = Column(Integer)
    website = Column(String(500))

    strategy_summary = Column(Text)
    sustainability_goals = Column(Text)
    sustainability_score = Column(Integer)

    # Buyer AI/Embedding fields
    embedding = Column(Vector(1024))
    embedding_text = Column(Text)
    embedding_updated_at = Column(DateTime(timezone=True))

    total_procurements = Column(Integer, default=0)
    active_framework_agreements = Column(Integer, default=0)
    expiring_contracts_12m = Column(Integer, default=0)
    avg_contract_length_years = Column(Numeric(4, 1))

    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="HILMA")
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    notices = relationship("ProcurementNotice", back_populates="buyer")
    framework_agreements = relationship("FrameworkAgreement", back_populates="buyer")
    spending_categories = relationship("BuyerSpendingCategory", back_populates="buyer")
    top_suppliers = relationship("BuyerTopSupplier", back_populates="buyer")


# ─── 6. Procurement Notices ───────────────────────────────────

class ProcurementNotice(Base):
    __tablename__ = "procurement_notices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    hilma_id = Column(String(50), unique=True, index=True)
    ted_id = Column(String(50), index=True)
    notice_number = Column(String(50))

    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id"), index=True)
    buyer_name = Column(String(500), nullable=False)
    buyer_type = Column(Enum('KUNTA','VALTIO','HYVINVOINTIALUE','YHTEISHANKINTAYKSIKKO','SEURAKUNTA','MUU_JULKINEN', name='buyer_type', create_type=False))

    title = Column(String(1000), nullable=False)
    description = Column(Text)
    notice_type = Column(Enum('PRIOR_INFORMATION','CONTRACT_NOTICE','CONTRACT_AWARD','DESIGN_CONTEST','VOLUNTARY_EX_ANTE','MODIFICATION','CONCESSION', name='notice_type', create_type=False), nullable=False)
    procedure_type = Column(Enum('OPEN','RESTRICTED','NEGOTIATED','COMPETITIVE_DIALOGUE','INNOVATION','DIRECT','FRAMEWORK','DPS', name='procurement_procedure', create_type=False))
    status = Column(Enum('PLANNED','OPEN','CLOSING','CLOSED','EVALUATION','AWARDED','CANCELLED', name='procurement_status', create_type=False), default="OPEN", index=True)

    cpv_main = Column(String(10), index=True)
    cpv_main_label = Column(String(500))
    cpv_additional = Column(JSONB, default=[])
    cpv_category = Column(String(100), index=True)

    estimated_value = Column(BigInteger)
    currency = Column(String(3), default="EUR")
    is_framework = Column(Boolean, default=False)
    is_lot_divided = Column(Boolean, default=False)
    lot_count = Column(Integer)

    publish_date = Column(Date, index=True)
    deadline = Column(DateTime(timezone=True))
    opening_date = Column(Date)

    region = Column(String(200), index=True)
    nuts_codes = Column(JSONB, default=[])
    threshold_type = Column(String(20))

    ai_summary = Column(Text)
    ai_keywords = Column(JSONB, default=[])
    ai_match_score = Column(Numeric(5, 2))

    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="HILMA")
    source_url = Column(String(1000))

    # Notice AI/Embedding fields
    embedding = Column(Vector(1024))
    embedding_text = Column(Text)
    embedding_updated_at = Column(DateTime(timezone=True))
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    buyer = relationship("PublicBuyer", back_populates="notices")
    lots = relationship("ProcurementLot", back_populates="notice")
    awards = relationship("ContractAward", back_populates="notice")


# ─── 7. Lots ──────────────────────────────────────────────────

class ProcurementLot(Base):
    __tablename__ = "procurement_lots"
    __table_args__ = (UniqueConstraint("notice_id", "lot_number"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    notice_id = Column(UUID(as_uuid=True), ForeignKey("procurement_notices.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_number = Column(Integer, nullable=False)
    title = Column(String(1000))
    description = Column(Text)
    cpv_main = Column(String(10))
    cpv_main_label = Column(String(500))
    estimated_value = Column(BigInteger)
    status = Column(String(50), default='ACTIVE')
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    notice = relationship("ProcurementNotice", back_populates="lots")


# ─── 8. Contract Awards ──────────────────────────────────────

class ContractAward(Base):
    __tablename__ = "contract_awards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    notice_id = Column(UUID(as_uuid=True), ForeignKey("procurement_notices.id"), index=True)
    lot_id = Column(UUID(as_uuid=True), ForeignKey("procurement_lots.id"))

    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id"), index=True)
    buyer_name = Column(String(500))

    supplier_company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), index=True)
    supplier_name = Column(String(500), nullable=False)
    supplier_business_id = Column(String(11), index=True)

    title = Column(String(1000))
    contract_value = Column(BigInteger)
    currency = Column(String(3), default="EUR")
    award_date = Column(Date, index=True)
    contract_start_date = Column(Date)
    contract_end_date = Column(Date)
    offers_received = Column(Integer)

    cpv_main = Column(String(10))
    cpv_category = Column(String(100))

    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="HILMA")
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    notice = relationship("ProcurementNotice", back_populates="awards")
    supplier = relationship("Company", back_populates="contract_awards", foreign_keys=[supplier_company_id])


# ─── 9-10. Spend & Frameworks ────────────────────────────────

class SpendData(Base):
    __tablename__ = "spend_data"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id"), index=True)
    buyer_name = Column(String(500))
    supplier_company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"))
    supplier_name = Column(String(500))
    supplier_business_id = Column(String(11))
    year = Column(Integer, nullable=False)
    month = Column(Integer)
    amount = Column(BigInteger, nullable=False)
    category = Column(String(200))
    industry_code = Column(String(10))
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="HANDATA")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FrameworkAgreement(Base):
    __tablename__ = "framework_agreements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    notice_id = Column(UUID(as_uuid=True), ForeignKey("procurement_notices.id"))
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id"), index=True)
    title = Column(String(1000), nullable=False)
    description = Column(Text)
    cpv_main = Column(String(10))
    cpv_category = Column(String(100))
    start_date = Column(Date)
    end_date = Column(Date, index=True)
    max_value = Column(BigInteger)
    suppliers = Column(JSONB, default=[])
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="HILMA")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    buyer = relationship("PublicBuyer", back_populates="framework_agreements")


# ─── 11-14. Domain, Tech, IP, Vehicles ───────────────────────

class Domain(Base):
    __tablename__ = "domains"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    domain_name = Column(String(253), unique=True, nullable=False)
    registrant_name = Column(String(500))
    registration_date = Column(Date)
    expiry_date = Column(Date)
    nameservers = Column(JSONB, default=[])
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="TRAFICOM_DOMAIN")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("Company", back_populates="domains")


class Technology(Base):
    __tablename__ = "technologies"
    __table_args__ = (UniqueConstraint("company_id", "technology_name", "detected_on"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    technology_name = Column(String(200), nullable=False, index=True)
    category = Column(String(100), index=True)
    version = Column(String(50))
    detected_on = Column(String(253))
    confidence = Column(Numeric(5, 2))
    first_detected = Column(Date)
    last_detected = Column(Date)
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="WEB_ANALYSIS")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("Company", back_populates="technologies")


class IPRight(Base):
    __tablename__ = "ip_rights"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    ip_type = Column(String(20), nullable=False)
    registration_number = Column(String(50))
    title = Column(String(1000))
    filing_date = Column(Date)
    registration_date = Column(Date)
    expiry_date = Column(Date)
    status = Column(String(50), default='ACTIVE')
    ipc_codes = Column(JSONB, default=[])
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="YTJ")
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("Company", back_populates="ip_rights")


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (UniqueConstraint("company_id", "snapshot_date"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    vehicle_count = Column(Integer)
    vehicle_categories = Column(JSONB, default={})
    snapshot_date = Column(Date)
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), default="TRAFICOM_VEHICLE")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ─── 15. Signals ──────────────────────────────────────────────

class Signal(Base):
    __tablename__ = "signals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id", ondelete="CASCADE"))
    person_id = Column(UUID(as_uuid=True), ForeignKey("people.id", ondelete="SET NULL"))

    signal_type = Column(Enum('NEWS','RECRUITMENT','CONTRACT_WIN','FINANCIAL_CHANGE','MANAGEMENT_CHANGE','NAME_CHANGE','ADDRESS_CHANGE','REGISTRATION','FUNDING','MERGER','BANKRUPTCY','PATENT','TRADEMARK', name='signal_type', create_type=False), nullable=False, index=True)
    title = Column(String(500))
    description = Column(Text)
    url = Column(String(1000))
    severity = Column(String(20), default="INFO")

    event_date = Column(Date, index=True)
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False))
    raw_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    company = relationship("Company", back_populates="signals", foreign_keys=[company_id])


# ─── 16-20. Supporting tables ─────────────────────────────────

class CPVCode(Base):
    __tablename__ = "cpv_codes"

    code = Column(String(10), primary_key=True)
    label_fi = Column(String(500))
    label_en = Column(String(500))
    parent_code = Column(String(10), ForeignKey("cpv_codes.code"))
    level = Column(Integer)
    category = Column(String(100))


class BidParticipation(Base):
    __tablename__ = "bid_participation"
    __table_args__ = (UniqueConstraint("company_id", "notice_id", "lot_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    notice_id = Column(UUID(as_uuid=True), ForeignKey("procurement_notices.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_id = Column(UUID(as_uuid=True), ForeignKey("procurement_lots.id"))
    bid_submitted = Column(Boolean, default=True)
    bid_value = Column(BigInteger)
    won = Column(Boolean)
    rejection_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DataImport(Base):
    __tablename__ = "data_imports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    source = Column(Enum('YTJ','PRH_XBRL','PRH_VIRRE','HILMA','TED','VEROHALLINTO','TRAFICOM_DOMAIN','TRAFICOM_VEHICLE','TILASTOKESKUS','DVV','HANDATA','ASIAKASTIETO','WEB_ANALYSIS','NEWS_SCRAPE','MANUAL', name='data_source', create_type=False), nullable=False, index=True)
    import_type = Column(String(50), nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    status = Column(String(20), default="RUNNING", index=True)
    records_processed = Column(Integer, default=0)
    records_created = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    error_message = Column(Text)
    metadata_ = Column("metadata", JSONB)


class BuyerSpendingCategory(Base):
    __tablename__ = "buyer_spending_categories"
    __table_args__ = (UniqueConstraint("buyer_id", "category", "year"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(200), nullable=False)
    year = Column(Integer, nullable=False)
    amount = Column(BigInteger, nullable=False)
    percentage = Column(Numeric(5, 2))

    buyer = relationship("PublicBuyer", back_populates="spending_categories")


class BuyerTopSupplier(Base):
    __tablename__ = "buyer_top_suppliers"
    __table_args__ = (UniqueConstraint("buyer_id", "supplier_name", "year"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("public_buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    supplier_company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"))
    supplier_name = Column(String(500), nullable=False)
    year = Column(Integer)
    total_value = Column(BigInteger, nullable=False)
    contract_count = Column(Integer, default=0)

    buyer = relationship("PublicBuyer", back_populates="top_suppliers")
