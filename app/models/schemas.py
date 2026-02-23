"""
DataCRM — Pydantic Schemas (API request/response models)
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ═══════════════════════════════════════════════════════════════
# COMPANY SCHEMAS
# ═══════════════════════════════════════════════════════════════

class CompanyBase(BaseModel):
    business_id: str = Field(..., pattern=r"^\d{7}-\d$", description="Y-tunnus")
    name: str
    company_form: Optional[str] = None
    industry_code: Optional[str] = None
    industry_label: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None

class CompanyCreate(CompanyBase):
    street_address: Optional[str] = None
    postal_code: Optional[str] = None
    municipality_code: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    vat_registered: bool = False
    prepayment_register: bool = False
    employer_register: bool = False
    trade_register: bool = False
    employee_count: Optional[int] = None
    founded_date: Optional[date] = None

class CompanyBrief(CompanyBase):
    """Suppea yritystieto listauksiin"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    employee_count: Optional[int] = None
    website: Optional[str] = None
    status: str = "ACTIVE"
    credit_rating: Optional[str] = None
    created_at: datetime

class FinancialStatementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    fiscal_year: int
    revenue: Optional[int] = None
    operating_profit: Optional[int] = None
    net_income: Optional[int] = None
    total_assets: Optional[int] = None
    equity: Optional[int] = None
    profit_margin: Optional[Decimal] = None
    equity_ratio: Optional[Decimal] = None
    revenue_change_pct: Optional[Decimal] = None
    taxable_income: Optional[int] = None

class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None

class CompanyRoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    person: PersonOut
    role: str
    role_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class DomainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    domain_name: str
    registration_date: Optional[date] = None

class TechnologyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    technology_name: str
    category: Optional[str] = None
    version: Optional[str] = None

class SignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    signal_type: str
    title: Optional[str] = None
    description: Optional[str] = None
    url: Optional[str] = None
    severity: str = "INFO"
    event_date: Optional[date] = None
    source: Optional[str] = None
    created_at: datetime

class CompanyFull(CompanyBase):
    """Täysi yritysprofiili kaikkine tietoineen"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    trade_names: list = []
    ai_industry_codes: list = []
    
    street_address: Optional[str] = None
    postal_code: Optional[str] = None
    municipality_code: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    
    registration_date: Optional[date] = None
    vat_registered: bool = False
    prepayment_register: bool = False
    employer_register: bool = False
    trade_register: bool = False
    
    employee_count: Optional[int] = None
    employee_count_range: Optional[str] = None
    founded_date: Optional[date] = None
    status: str = "ACTIVE"
    
    credit_rating: Optional[str] = None
    credit_score: Optional[int] = None
    payment_defaults: int = 0
    
    created_at: datetime
    updated_at: datetime
    
    # Nested data
    financial_statements: list[FinancialStatementOut] = []
    roles: list[CompanyRoleOut] = []
    domains: list[DomainOut] = []
    technologies: list[TechnologyOut] = []
    signals: list[SignalOut] = []
    
    # Aggregated stats
    won_contracts: int = 0
    total_contract_value: int = 0


# ═══════════════════════════════════════════════════════════════
# PROCUREMENT SCHEMAS
# ═══════════════════════════════════════════════════════════════

class ProcurementNoticeBrief(BaseModel):
    """Hankintailmoitus listaukseen"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    hilma_id: Optional[str] = None
    title: str
    buyer_name: str
    buyer_type: Optional[str] = None
    cpv_main: Optional[str] = None
    cpv_main_label: Optional[str] = None
    cpv_category: Optional[str] = None
    estimated_value: Optional[int] = None
    publish_date: Optional[date] = None
    deadline: Optional[datetime] = None
    status: str
    region: Optional[str] = None
    threshold_type: Optional[str] = None
    is_framework: bool = False

class ProcurementNoticeFull(ProcurementNoticeBrief):
    """Täysi hankintailmoitus"""
    ted_id: Optional[str] = None
    notice_type: str
    procedure_type: Optional[str] = None
    description: Optional[str] = None
    cpv_additional: list = []
    currency: str = "EUR"
    is_lot_divided: bool = False
    lot_count: Optional[int] = None
    opening_date: Optional[date] = None
    nuts_codes: list = []
    ai_summary: Optional[str] = None
    ai_keywords: list = []
    source_url: Optional[str] = None
    created_at: datetime
    
    # Nested
    lots: list = []
    awards: list = []

class ContractAwardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    supplier_name: str
    supplier_business_id: Optional[str] = None
    buyer_name: Optional[str] = None
    title: Optional[str] = None
    contract_value: Optional[int] = None
    award_date: Optional[date] = None
    contract_start_date: Optional[date] = None
    contract_end_date: Optional[date] = None
    offers_received: Optional[int] = None
    cpv_main: Optional[str] = None
    cpv_category: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# PUBLIC BUYER SCHEMAS
# ═══════════════════════════════════════════════════════════════

class BuyerSpendingCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    category: str
    year: int
    amount: int
    percentage: Optional[Decimal] = None

class BuyerTopSupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    supplier_name: str
    total_value: int
    contract_count: int = 0

class PublicBuyerBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    business_id: Optional[str] = None
    name: str
    buyer_type: str
    region: Optional[str] = None
    population: Optional[int] = None
    procurement_budget: Optional[int] = None
    total_procurements: int = 0
    active_framework_agreements: int = 0
    expiring_contracts_12m: int = 0
    sustainability_score: Optional[int] = None

class PublicBuyerFull(PublicBuyerBrief):
    """Täysi hankintayksikköprofiili"""
    city: Optional[str] = None
    total_budget: Optional[int] = None
    employee_count: Optional[int] = None
    website: Optional[str] = None
    strategy_summary: Optional[str] = None
    sustainability_goals: Optional[str] = None
    avg_contract_length_years: Optional[Decimal] = None
    created_at: datetime
    
    spending_categories: list[BuyerSpendingCategoryOut] = []
    top_suppliers: list[BuyerTopSupplierOut] = []
    recent_notices: list[ProcurementNoticeBrief] = []


# ═══════════════════════════════════════════════════════════════
# ANALYTICS / DASHBOARD SCHEMAS
# ═══════════════════════════════════════════════════════════════

class DashboardStats(BaseModel):
    total_companies: int
    total_buyers: int
    open_notices: int
    total_notices: int
    total_procurement_value: int
    total_buyer_budget: int
    recent_signals: int

class CPVCategoryStats(BaseModel):
    cpv_category: str
    notice_count: int
    total_value: int
    avg_value: int
    open_count: int

class RegionStats(BaseModel):
    region: str
    notice_count: int
    total_value: int
    buyer_count: int

class TimelinePoint(BaseModel):
    month: str
    notice_count: int
    total_value: int

class ProcurementAnalytics(BaseModel):
    by_cpv: list[CPVCategoryStats]
    by_region: list[RegionStats]
    by_buyer_type: dict[str, dict]
    timeline: list[TimelinePoint]


# ═══════════════════════════════════════════════════════════════
# SEARCH & PAGINATION
# ═══════════════════════════════════════════════════════════════

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int

class SearchParams(BaseModel):
    q: Optional[str] = None
    city: Optional[str] = None
    industry_code: Optional[str] = None
    min_revenue: Optional[int] = None
    max_revenue: Optional[int] = None
    min_employees: Optional[int] = None
    credit_rating: Optional[str] = None
    status: Optional[str] = "ACTIVE"
    page: int = 1
    page_size: int = 25

class ProcurementSearchParams(BaseModel):
    q: Optional[str] = None
    status: Optional[str] = None
    buyer_type: Optional[str] = None
    cpv_main: Optional[str] = None
    cpv_category: Optional[str] = None
    region: Optional[str] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    threshold_type: Optional[str] = None
    deadline_before: Optional[date] = None
    deadline_after: Optional[date] = None
    page: int = 1
    page_size: int = 25
