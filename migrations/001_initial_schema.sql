-- ═══════════════════════════════════════════════════════════════
-- DataCRM — PostgreSQL Schema v1.0
-- Yritystieto & Julkiset Hankinnat
-- ═══════════════════════════════════════════════════════════════
-- Lähteet: YTJ/PRH, HILMA AVP, PRH XBRL, Verohallinto,
--          Traficom, Tilastokeskus, Handata, TED eForms
-- ═══════════════════════════════════════════════════════════════

-- Tarvittavat extensiot
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";       -- trigram-haku
CREATE EXTENSION IF NOT EXISTS "btree_gin";      -- GIN-indeksit

-- ═══════════════════════════════════════════════════════════════
-- ENUM-TYYPIT
-- ═══════════════════════════════════════════════════════════════

CREATE TYPE company_form AS ENUM (
    'OY',       -- Osakeyhtiö
    'OYJ',      -- Julkinen osakeyhtiö
    'KY',       -- Kommandiittiyhtiö
    'AY',       -- Avoin yhtiö
    'OK',       -- Osuuskunta
    'TMI',      -- Toiminimi
    'SÄÄ',      -- Säätiö
    'RY',       -- Yhdistys
    'VOJ',      -- Valtion liikelaitos
    'KL',       -- Kuntayhtymä
    'MUU'       -- Muu
);

CREATE TYPE buyer_type AS ENUM (
    'KUNTA',
    'VALTIO',
    'HYVINVOINTIALUE',
    'YHTEISHANKINTAYKSIKKO',
    'SEURAKUNTA',
    'MUU_JULKINEN'
);

CREATE TYPE procurement_status AS ENUM (
    'PLANNED',          -- Ennakkoilmoitus
    'OPEN',             -- Avoin
    'CLOSING',          -- Sulkeutumassa (< 7 pv)
    'CLOSED',           -- Tarjousaika päättynyt
    'EVALUATION',       -- Arviointi käynnissä
    'AWARDED',          -- Sopimus myönnetty
    'CANCELLED'         -- Peruutettu
);

CREATE TYPE procurement_procedure AS ENUM (
    'OPEN',             -- Avoin menettely
    'RESTRICTED',       -- Rajoitettu menettely
    'NEGOTIATED',       -- Neuvottelumenettely
    'COMPETITIVE_DIALOGUE', -- Kilpailullinen neuvottelu
    'INNOVATION',       -- Innovaatiokumppanuus
    'DIRECT',           -- Suorahankinta
    'FRAMEWORK',        -- Puitejärjestely
    'DPS'               -- Dynaaminen hankintajärjestelmä
);

CREATE TYPE notice_type AS ENUM (
    'PRIOR_INFORMATION',     -- Ennakkoilmoitus
    'CONTRACT_NOTICE',       -- Hankintailmoitus
    'CONTRACT_AWARD',        -- Jälki-ilmoitus
    'DESIGN_CONTEST',        -- Suunnittelukilpailu
    'VOLUNTARY_EX_ANTE',     -- Vapaaehtoinen ilmoitus
    'MODIFICATION',          -- Muutosilmoitus
    'CONCESSION'             -- Käyttöoikeussopimus
);

CREATE TYPE signal_type AS ENUM (
    'NEWS',             -- Uutinen
    'RECRUITMENT',      -- Rekrytointi
    'CONTRACT_WIN',     -- Sopimuksen voitto
    'FINANCIAL_CHANGE', -- Taloudellinen muutos
    'MANAGEMENT_CHANGE',-- Johdon muutos
    'NAME_CHANGE',      -- Nimenmuutos
    'ADDRESS_CHANGE',   -- Osoitteen muutos
    'REGISTRATION',     -- Rekisteröinti
    'FUNDING',          -- Rahoitus
    'MERGER',           -- Yritysjärjestely
    'BANKRUPTCY',       -- Konkurssi
    'PATENT',           -- Patentti
    'TRADEMARK'         -- Tavaramerkki
);

CREATE TYPE data_source AS ENUM (
    'YTJ',              -- Yritys- ja yhteisötietojärjestelmä
    'PRH_XBRL',         -- PRH digitaaliset tilinpäätökset
    'PRH_VIRRE',        -- PRH Virre (kaupallinen)
    'HILMA',            -- HILMA AVP API
    'TED',              -- TED eForms
    'VEROHALLINTO',     -- Verohallinnon julkiset tiedot
    'TRAFICOM_DOMAIN',  -- Traficom .fi-verkkotunnukset
    'TRAFICOM_VEHICLE', -- Traficom ajoneuvorekisteri
    'TILASTOKESKUS',    -- Tilastokeskus PxWeb
    'DVV',              -- Digi- ja väestötietovirasto
    'HANDATA',          -- Handata.fi ostolaskudata
    'ASIAKASTIETO',     -- Asiakastieto/Enento
    'WEB_ANALYSIS',     -- Verkkosivuanalyysi
    'NEWS_SCRAPE',      -- Uutisseuranta
    'MANUAL'            -- Manuaalinen syöttö
);


-- ═══════════════════════════════════════════════════════════════
-- 1. YRITYKSET (Companies)
-- Lähde: YTJ/PRH API (avoindata.prh.fi)
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE companies (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    business_id         VARCHAR(11) NOT NULL UNIQUE,    -- Y-tunnus (1234567-8)
    name                VARCHAR(500) NOT NULL,
    trade_names         JSONB DEFAULT '[]',             -- Aputoiminimet
    company_form        company_form,
    industry_code       VARCHAR(10),                    -- TOL 2008 -koodi
    industry_label      VARCHAR(500),                   -- TOL-kuvaus
    ai_industry_codes   JSONB DEFAULT '[]',             -- AI-luokittelu (700+ segmenttiä)
    
    -- Sijainti
    street_address      VARCHAR(500),
    postal_code         VARCHAR(10),
    city                VARCHAR(200),
    municipality_code   VARCHAR(5),                     -- Kuntanumero
    region              VARCHAR(200),
    country             VARCHAR(3) DEFAULT 'FI',
    latitude            DECIMAL(10, 7),
    longitude           DECIMAL(10, 7),
    
    -- Yhteystiedot
    phone               VARCHAR(50),
    email               VARCHAR(300),
    website             VARCHAR(500),
    
    -- Rekisteritiedot (YTJ)
    registration_date   DATE,
    deregistration_date DATE,                           -- NULL = aktiivinen
    vat_registered      BOOLEAN DEFAULT FALSE,          -- ALV-rekisteri
    prepayment_register BOOLEAN DEFAULT FALSE,          -- Ennakkoperintärekisteri
    employer_register   BOOLEAN DEFAULT FALSE,          -- Työnantajarekisteri
    trade_register      BOOLEAN DEFAULT FALSE,          -- Kaupparekisteri
    
    -- Lisätiedot
    employee_count      INTEGER,
    employee_count_range VARCHAR(20),                   -- "1-4", "5-9", "10-19" jne.
    founded_date        DATE,
    status              VARCHAR(50) DEFAULT 'ACTIVE',   -- ACTIVE, DISSOLVED, BANKRUPT
    
    -- Luottotiedot (Asiakastieto)
    credit_rating       VARCHAR(10),
    credit_score        INTEGER,
    payment_defaults    INTEGER DEFAULT 0,
    
    -- Metadata
    source              data_source DEFAULT 'YTJ',
    raw_data            JSONB,                          -- Alkuperäinen API-vastaus
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    last_synced_at      TIMESTAMPTZ
);

CREATE INDEX idx_companies_business_id ON companies(business_id);
CREATE INDEX idx_companies_name_trgm ON companies USING gin(name gin_trgm_ops);
CREATE INDEX idx_companies_city ON companies(city);
CREATE INDEX idx_companies_industry ON companies(industry_code);
CREATE INDEX idx_companies_status ON companies(status);
CREATE INDEX idx_companies_municipality ON companies(municipality_code);
CREATE INDEX idx_companies_updated ON companies(updated_at);


-- ═══════════════════════════════════════════════════════════════
-- 2. TILINPÄÄTÖKSET (Financial Statements)
-- Lähde: PRH XBRL API + Verohallinto CSV
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE financial_statements (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    fiscal_year         INTEGER NOT NULL,
    fiscal_year_start   DATE,
    fiscal_year_end     DATE,
    
    -- Tuloslaskelma
    revenue             BIGINT,                         -- Liikevaihto (sentit)
    operating_profit    BIGINT,                         -- Liiketulos
    profit_before_tax   BIGINT,                         -- Tulos ennen veroja
    net_income          BIGINT,                         -- Tilikauden tulos
    
    -- Tase
    total_assets        BIGINT,                         -- Taseen loppusumma
    equity              BIGINT,                         -- Oma pääoma
    total_liabilities   BIGINT,                         -- Vieras pääoma
    
    -- Tunnusluvut (lasketut)
    profit_margin       DECIMAL(8, 2),                  -- Tulosprosentti
    equity_ratio        DECIMAL(8, 2),                  -- Omavaraisuusaste
    current_ratio       DECIMAL(8, 2),                  -- Quick ratio
    roe                 DECIMAL(8, 2),                  -- Oman pääoman tuotto
    debt_to_equity      DECIMAL(8, 2),                  -- Velkaantumisaste
    revenue_change_pct  DECIMAL(8, 2),                  -- Liikevaihdon muutos-%
    
    -- Verohallinnon tiedot
    taxable_income      BIGINT,                         -- Verotettava tulo
    corporate_tax_paid  BIGINT,                         -- Yhteisövero
    
    -- Metadata
    source              data_source DEFAULT 'PRH_XBRL',
    xbrl_filing_id      VARCHAR(100),
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, fiscal_year)
);

CREATE INDEX idx_financials_company ON financial_statements(company_id);
CREATE INDEX idx_financials_year ON financial_statements(fiscal_year DESC);
CREATE INDEX idx_financials_revenue ON financial_statements(revenue DESC NULLS LAST);


-- ═══════════════════════════════════════════════════════════════
-- 3. HENKILÖT / PÄÄTÖKSENTEKIJÄT (People)
-- Lähde: PRH Kaupparekisteri, Virre, verkkoanalyysi
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE people (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name          VARCHAR(200),
    last_name           VARCHAR(200),
    full_name           VARCHAR(500) NOT NULL,
    email               VARCHAR(300),
    phone               VARCHAR(50),
    linkedin_url        VARCHAR(500),
    
    source              data_source DEFAULT 'YTJ',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_people_name_trgm ON people USING gin(full_name gin_trgm_ops);

-- Henkilön roolit yrityksissä (many-to-many)
CREATE TABLE company_roles (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    person_id           UUID NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    role                VARCHAR(200) NOT NULL,          -- "Toimitusjohtaja", "Hallituksen jäsen" jne.
    role_type           VARCHAR(50),                    -- CEO, BOARD_MEMBER, BOARD_CHAIR, AUDITOR, PROCURATION
    start_date          DATE,
    end_date            DATE,                           -- NULL = aktiivinen
    source              data_source DEFAULT 'YTJ',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, person_id, role, start_date)
);

CREATE INDEX idx_company_roles_company ON company_roles(company_id);
CREATE INDEX idx_company_roles_person ON company_roles(person_id);


-- ═══════════════════════════════════════════════════════════════
-- 4. OMISTUSSUHTEET (Ownership)
-- Lähde: PRH Kaupparekisteri, Virre
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE ownership (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    owner_company_id    UUID REFERENCES companies(id),   -- Jos omistaja on yritys
    owner_person_id     UUID REFERENCES people(id),      -- Jos omistaja on henkilö
    owner_name          VARCHAR(500),                    -- Varmuuskopionimi
    ownership_pct       DECIMAL(8, 4),
    share_count         BIGINT,
    beneficial_owner    BOOLEAN DEFAULT FALSE,           -- Tosiasiallinen edunsaaja
    relationship_type   VARCHAR(50),                     -- PARENT, SUBSIDIARY, ASSOCIATE
    source              data_source DEFAULT 'YTJ',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    CHECK (owner_company_id IS NOT NULL OR owner_person_id IS NOT NULL OR owner_name IS NOT NULL)
);

CREATE INDEX idx_ownership_company ON ownership(company_id);
CREATE INDEX idx_ownership_owner_company ON ownership(owner_company_id);


-- ═══════════════════════════════════════════════════════════════
-- 5. JULKISET HANKINTAYKSIKÖT (Public Buyers)
-- Lähde: HILMA, Handata, DVV PTV
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE public_buyers (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    business_id         VARCHAR(11) UNIQUE,              -- Y-tunnus
    name                VARCHAR(500) NOT NULL,
    buyer_type          buyer_type NOT NULL,
    
    -- Sijainti
    region              VARCHAR(200),
    municipality_code   VARCHAR(5),
    street_address      VARCHAR(500),
    postal_code         VARCHAR(10),
    city                VARCHAR(200),
    
    -- Yleistiedot
    population          INTEGER,                         -- Väestö (kunnille)
    total_budget        BIGINT,                          -- Kokonaisbudjetti
    procurement_budget  BIGINT,                          -- Hankintabudjetti
    employee_count      INTEGER,
    website             VARCHAR(500),
    
    -- Hankintastrategia
    strategy_summary    TEXT,
    sustainability_goals TEXT,
    sustainability_score INTEGER,                         -- 0-100
    
    -- Tilastot (denormalisoitu nopeutta varten)
    total_procurements      INTEGER DEFAULT 0,
    active_framework_agreements INTEGER DEFAULT 0,
    expiring_contracts_12m  INTEGER DEFAULT 0,           -- Seuraavat 12 kk
    avg_contract_length_years DECIMAL(4, 1),
    
    -- Metadata
    source              data_source DEFAULT 'HILMA',
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_buyers_business_id ON public_buyers(business_id);
CREATE INDEX idx_buyers_type ON public_buyers(buyer_type);
CREATE INDEX idx_buyers_name_trgm ON public_buyers USING gin(name gin_trgm_ops);
CREATE INDEX idx_buyers_region ON public_buyers(region);


-- ═══════════════════════════════════════════════════════════════
-- 6. HANKINTAILMOITUKSET (Procurement Notices)
-- Lähde: HILMA AVP Read API, TED eForms
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE procurement_notices (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    hilma_id            VARCHAR(50) UNIQUE,              -- HILMA-tunniste
    ted_id              VARCHAR(50),                     -- TED-tunniste (EU-hankinnat)
    notice_number       VARCHAR(50),                     -- Ilmoitusnumero
    
    -- Hankintayksikkö
    buyer_id            UUID REFERENCES public_buyers(id),
    buyer_name          VARCHAR(500) NOT NULL,           -- Denormalisoitu
    buyer_type          buyer_type,
    
    -- Hankinnan tiedot
    title               VARCHAR(1000) NOT NULL,
    description         TEXT,
    notice_type         notice_type NOT NULL,
    procedure_type      procurement_procedure,
    status              procurement_status DEFAULT 'OPEN',
    
    -- CPV-koodit
    cpv_main            VARCHAR(10),                     -- Pää-CPV (esim. 72000000)
    cpv_main_label      VARCHAR(500),
    cpv_additional      JSONB DEFAULT '[]',              -- Lisä-CPV-koodit
    cpv_category         VARCHAR(100),                   -- Yksinkertaistettu luokka (IT, Rakentaminen jne.)
    
    -- Arvot ja laajuus
    estimated_value     BIGINT,                          -- Ennakoitu arvo (sentit)
    currency            VARCHAR(3) DEFAULT 'EUR',
    is_framework        BOOLEAN DEFAULT FALSE,           -- Puitejärjestely
    is_lot_divided      BOOLEAN DEFAULT FALSE,           -- Osiin jaettu
    lot_count           INTEGER,
    
    -- Aikataulut
    publish_date        DATE,
    deadline            TIMESTAMPTZ,                     -- Tarjousten jättöaika
    opening_date        DATE,                            -- Tarjousten avaus
    
    -- Maantiede
    region              VARCHAR(200),
    nuts_codes          JSONB DEFAULT '[]',              -- NUTS-aluekoodit
    
    -- Hankinnan tyyppi
    threshold_type      VARCHAR(20),                     -- 'EU', 'NATIONAL', 'SMALL'
    
    -- AI-rikastetut kentät
    ai_summary          TEXT,                            -- AI-tiivistelmä
    ai_keywords         JSONB DEFAULT '[]',
    ai_match_score      DECIMAL(5, 2),                   -- Osumatarkkuus
    
    -- Metadata
    source              data_source DEFAULT 'HILMA',
    source_url          VARCHAR(1000),
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_notices_hilma_id ON procurement_notices(hilma_id);
CREATE INDEX idx_notices_ted_id ON procurement_notices(ted_id);
CREATE INDEX idx_notices_buyer ON procurement_notices(buyer_id);
CREATE INDEX idx_notices_status ON procurement_notices(status);
CREATE INDEX idx_notices_cpv ON procurement_notices(cpv_main);
CREATE INDEX idx_notices_deadline ON procurement_notices(deadline);
CREATE INDEX idx_notices_publish ON procurement_notices(publish_date DESC);
CREATE INDEX idx_notices_value ON procurement_notices(estimated_value DESC NULLS LAST);
CREATE INDEX idx_notices_title_trgm ON procurement_notices USING gin(title gin_trgm_ops);
CREATE INDEX idx_notices_region ON procurement_notices(region);
CREATE INDEX idx_notices_threshold ON procurement_notices(threshold_type);
CREATE INDEX idx_notices_cpv_category ON procurement_notices(cpv_category);


-- ═══════════════════════════════════════════════════════════════
-- 7. HANKINNAN OSAT / ERÄT (Lots)
-- Lähde: HILMA AVP
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE procurement_lots (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    notice_id           UUID NOT NULL REFERENCES procurement_notices(id) ON DELETE CASCADE,
    lot_number          INTEGER NOT NULL,
    title               VARCHAR(1000),
    description         TEXT,
    cpv_main            VARCHAR(10),
    cpv_main_label      VARCHAR(500),
    estimated_value     BIGINT,
    status              procurement_status,
    
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(notice_id, lot_number)
);

CREATE INDEX idx_lots_notice ON procurement_lots(notice_id);


-- ═══════════════════════════════════════════════════════════════
-- 8. SOPIMUKSET / MYÖNNÖT (Contract Awards)
-- Lähde: HILMA jälki-ilmoitukset, Handata
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE contract_awards (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    notice_id           UUID REFERENCES procurement_notices(id),
    lot_id              UUID REFERENCES procurement_lots(id),
    
    -- Ostaja
    buyer_id            UUID REFERENCES public_buyers(id),
    buyer_name          VARCHAR(500),
    
    -- Toimittaja
    supplier_company_id UUID REFERENCES companies(id),
    supplier_name       VARCHAR(500) NOT NULL,
    supplier_business_id VARCHAR(11),
    
    -- Sopimuksen tiedot
    title               VARCHAR(1000),
    contract_value      BIGINT,                          -- Sopimuksen arvo (sentit)
    currency            VARCHAR(3) DEFAULT 'EUR',
    award_date          DATE,
    contract_start_date DATE,
    contract_end_date   DATE,
    offers_received     INTEGER,                         -- Tarjousten lukumäärä
    
    -- Luokittelu
    cpv_main            VARCHAR(10),
    cpv_category        VARCHAR(100),
    
    -- Metadata
    source              data_source DEFAULT 'HILMA',
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_awards_notice ON contract_awards(notice_id);
CREATE INDEX idx_awards_buyer ON contract_awards(buyer_id);
CREATE INDEX idx_awards_supplier ON contract_awards(supplier_company_id);
CREATE INDEX idx_awards_supplier_bid ON contract_awards(supplier_business_id);
CREATE INDEX idx_awards_date ON contract_awards(award_date DESC);
CREATE INDEX idx_awards_value ON contract_awards(contract_value DESC NULLS LAST);
CREATE INDEX idx_awards_cpv ON contract_awards(cpv_main);


-- ═══════════════════════════════════════════════════════════════
-- 9. OSTOLASKUDATA (Invoice/Spend Data)
-- Lähde: Handata.fi
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE spend_data (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id            UUID REFERENCES public_buyers(id),
    buyer_name          VARCHAR(500),
    
    supplier_company_id UUID REFERENCES companies(id),
    supplier_name       VARCHAR(500),
    supplier_business_id VARCHAR(11),
    
    year                INTEGER NOT NULL,
    month               INTEGER,                         -- NULL = vuositieto
    amount              BIGINT NOT NULL,                 -- Summa (sentit)
    category            VARCHAR(200),                    -- Handata-luokittelu
    industry_code       VARCHAR(10),                     -- Toimialakoodi
    
    source              data_source DEFAULT 'HANDATA',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_spend_buyer ON spend_data(buyer_id);
CREATE INDEX idx_spend_supplier ON spend_data(supplier_company_id);
CREATE INDEX idx_spend_year ON spend_data(year, month);
CREATE INDEX idx_spend_category ON spend_data(category);


-- ═══════════════════════════════════════════════════════════════
-- 10. PUITESOPIMUKSET (Framework Agreements)
-- Lähde: HILMA, Hansel, KL-Kuntahankinnat
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE framework_agreements (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    notice_id           UUID REFERENCES procurement_notices(id),
    buyer_id            UUID REFERENCES public_buyers(id),
    
    title               VARCHAR(1000) NOT NULL,
    description         TEXT,
    cpv_main            VARCHAR(10),
    cpv_category        VARCHAR(100),
    
    start_date          DATE,
    end_date            DATE,
    max_value           BIGINT,                          -- Enimmäisarvo
    
    -- Toimittajat puitejärjestelyssä
    suppliers           JSONB DEFAULT '[]',              -- [{business_id, name}]
    
    source              data_source DEFAULT 'HILMA',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_framework_buyer ON framework_agreements(buyer_id);
CREATE INDEX idx_framework_end ON framework_agreements(end_date);
CREATE INDEX idx_framework_cpv ON framework_agreements(cpv_main);


-- ═══════════════════════════════════════════════════════════════
-- 11. VERKKOTUNNUKSET (Domains)
-- Lähde: Traficom .fi-verkkotunnusrekisteri
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE domains (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID REFERENCES companies(id) ON DELETE CASCADE,
    domain_name         VARCHAR(253) NOT NULL UNIQUE,
    registrant_name     VARCHAR(500),
    registration_date   DATE,
    expiry_date         DATE,
    nameservers         JSONB DEFAULT '[]',
    
    source              data_source DEFAULT 'TRAFICOM_DOMAIN',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_domains_company ON domains(company_id);
CREATE INDEX idx_domains_name ON domains(domain_name);


-- ═══════════════════════════════════════════════════════════════
-- 12. TEKNOLOGIAT (Tech Stack)
-- Lähde: Verkkoanalyysi (Wappalyzer-tyylinen)
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE technologies (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    technology_name     VARCHAR(200) NOT NULL,
    category            VARCHAR(100),                    -- "CRM", "Analytics", "CMS", "Cloud" jne.
    version             VARCHAR(50),
    detected_on         VARCHAR(253),                    -- Millä domainilla havaittu
    confidence          DECIMAL(5, 2),                   -- 0-100
    first_detected      DATE,
    last_detected       DATE,
    
    source              data_source DEFAULT 'WEB_ANALYSIS',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, technology_name, detected_on)
);

CREATE INDEX idx_tech_company ON technologies(company_id);
CREATE INDEX idx_tech_name ON technologies(technology_name);
CREATE INDEX idx_tech_category ON technologies(category);


-- ═══════════════════════════════════════════════════════════════
-- 13. PATENTIT JA TAVARAMERKIT (IP Rights)
-- Lähde: PRH patentti- ja tavaramerkkitietokanta
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE ip_rights (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID REFERENCES companies(id) ON DELETE CASCADE,
    ip_type             VARCHAR(20) NOT NULL,            -- PATENT, TRADEMARK, UTILITY_MODEL
    registration_number VARCHAR(50),
    title               VARCHAR(1000),
    filing_date         DATE,
    registration_date   DATE,
    expiry_date         DATE,
    status              VARCHAR(50),                     -- ACTIVE, EXPIRED, PENDING
    ipc_codes           JSONB DEFAULT '[]',              -- Kansainväliset patenttiluokat
    
    source              data_source DEFAULT 'YTJ',
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ip_company ON ip_rights(company_id);
CREATE INDEX idx_ip_type ON ip_rights(ip_type);


-- ═══════════════════════════════════════════════════════════════
-- 14. AJONEUVOT (Vehicles)
-- Lähde: Traficom ajoneuvorekisteri
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE vehicles (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID REFERENCES companies(id) ON DELETE CASCADE,
    vehicle_count       INTEGER,
    vehicle_categories  JSONB DEFAULT '{}',              -- {"M1": 45, "N1": 12, "N2": 5}
    snapshot_date       DATE,
    
    source              data_source DEFAULT 'TRAFICOM_VEHICLE',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, snapshot_date)
);

CREATE INDEX idx_vehicles_company ON vehicles(company_id);


-- ═══════════════════════════════════════════════════════════════
-- 15. SIGNAALIT JA TAPAHTUMAT (Signals)
-- Lähde: Uutisseuranta, rekisteri-ilmoitukset, rekrytoinnit
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE signals (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID REFERENCES companies(id) ON DELETE CASCADE,
    buyer_id            UUID REFERENCES public_buyers(id) ON DELETE CASCADE,
    person_id           UUID REFERENCES people(id) ON DELETE SET NULL,
    
    signal_type         signal_type NOT NULL,
    title               VARCHAR(500),
    description         TEXT,
    url                 VARCHAR(1000),
    severity            VARCHAR(20) DEFAULT 'INFO',      -- INFO, LOW, MEDIUM, HIGH, CRITICAL
    
    event_date          DATE,
    source              data_source,
    raw_data            JSONB,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    
    CHECK (company_id IS NOT NULL OR buyer_id IS NOT NULL)
);

CREATE INDEX idx_signals_company ON signals(company_id);
CREATE INDEX idx_signals_buyer ON signals(buyer_id);
CREATE INDEX idx_signals_type ON signals(signal_type);
CREATE INDEX idx_signals_date ON signals(event_date DESC);
CREATE INDEX idx_signals_created ON signals(created_at DESC);


-- ═══════════════════════════════════════════════════════════════
-- 16. CPV-KOODISTO (Common Procurement Vocabulary)
-- Lähde: EU CPV-koodisto
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE cpv_codes (
    code                VARCHAR(10) PRIMARY KEY,
    label_fi            VARCHAR(500),
    label_en            VARCHAR(500),
    parent_code         VARCHAR(10) REFERENCES cpv_codes(code),
    level               INTEGER,                         -- 0=divisio, 1=ryhmä, 2=luokka jne.
    category            VARCHAR(100)                     -- Yksinkertaistettu kategoria
);

CREATE INDEX idx_cpv_parent ON cpv_codes(parent_code);
CREATE INDEX idx_cpv_category ON cpv_codes(category);


-- ═══════════════════════════════════════════════════════════════
-- 17. TARJOUSOSALLISTUMISET (Bid Tracking)
-- Lähde: HILMA jälki-ilmoitukset, manuaalinen
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE bid_participation (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id          UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    notice_id           UUID NOT NULL REFERENCES procurement_notices(id) ON DELETE CASCADE,
    lot_id              UUID REFERENCES procurement_lots(id),
    
    bid_submitted       BOOLEAN DEFAULT TRUE,
    bid_value           BIGINT,                          -- Tarjouksen arvo
    won                 BOOLEAN,
    rejection_reason    TEXT,
    
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(company_id, notice_id, lot_id)
);

CREATE INDEX idx_bids_company ON bid_participation(company_id);
CREATE INDEX idx_bids_notice ON bid_participation(notice_id);


-- ═══════════════════════════════════════════════════════════════
-- 18. DATAN TUONTILOKI (Data Import Log)
-- Seuranta datan tuonnista ja päivityksistä
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE data_imports (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source              data_source NOT NULL,
    import_type         VARCHAR(50) NOT NULL,            -- FULL, INCREMENTAL, MANUAL
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMPTZ,
    status              VARCHAR(20) DEFAULT 'RUNNING',   -- RUNNING, COMPLETED, FAILED
    records_processed   INTEGER DEFAULT 0,
    records_created     INTEGER DEFAULT 0,
    records_updated     INTEGER DEFAULT 0,
    records_failed      INTEGER DEFAULT 0,
    error_message       TEXT,
    metadata            JSONB
);

CREATE INDEX idx_imports_source ON data_imports(source);
CREATE INDEX idx_imports_status ON data_imports(status);


-- ═══════════════════════════════════════════════════════════════
-- 19. HANKINTAYKSIKÖIDEN HANKINTAKATEGORIAT (Buyer Spending)
-- Denormalisoitu analytiikkataulu
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE buyer_spending_categories (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id            UUID NOT NULL REFERENCES public_buyers(id) ON DELETE CASCADE,
    category            VARCHAR(200) NOT NULL,
    year                INTEGER NOT NULL,
    amount              BIGINT NOT NULL,                 -- Sentit
    percentage          DECIMAL(5, 2),
    
    UNIQUE(buyer_id, category, year)
);

CREATE INDEX idx_buyer_spending_buyer ON buyer_spending_categories(buyer_id);
CREATE INDEX idx_buyer_spending_year ON buyer_spending_categories(year);


-- ═══════════════════════════════════════════════════════════════
-- 20. HANKINTAYKSIKÖIDEN TOP-TOIMITTAJAT (Buyer-Supplier)
-- Denormalisoitu analytiikkataulu
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE buyer_top_suppliers (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id            UUID NOT NULL REFERENCES public_buyers(id) ON DELETE CASCADE,
    supplier_company_id UUID REFERENCES companies(id),
    supplier_name       VARCHAR(500) NOT NULL,
    year                INTEGER,
    total_value         BIGINT NOT NULL,
    contract_count      INTEGER DEFAULT 0,
    
    UNIQUE(buyer_id, supplier_name, year)
);

CREATE INDEX idx_buyer_suppliers_buyer ON buyer_top_suppliers(buyer_id);
CREATE INDEX idx_buyer_suppliers_value ON buyer_top_suppliers(total_value DESC);


-- ═══════════════════════════════════════════════════════════════
-- UPDATED_AT TRIGGER
-- ═══════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_companies_updated
    BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_buyers_updated
    BEFORE UPDATE ON public_buyers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_notices_updated
    BEFORE UPDATE ON procurement_notices
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_frameworks_updated
    BEFORE UPDATE ON framework_agreements
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();


-- ═══════════════════════════════════════════════════════════════
-- HYÖDYLLISIÄ NÄKYMIÄ (Views)
-- ═══════════════════════════════════════════════════════════════

-- Aktiiviset avoimet hankinnat yhteenvetona
CREATE VIEW v_open_procurements AS
SELECT
    pn.id,
    pn.hilma_id,
    pn.title,
    pn.buyer_name,
    pn.buyer_type,
    pn.cpv_main,
    pn.cpv_main_label,
    pn.cpv_category,
    pn.estimated_value,
    pn.publish_date,
    pn.deadline,
    pn.status,
    pn.threshold_type,
    pn.region,
    pn.is_framework,
    EXTRACT(DAY FROM pn.deadline - NOW()) AS days_remaining
FROM procurement_notices pn
WHERE pn.status IN ('OPEN', 'CLOSING')
ORDER BY pn.deadline ASC;

-- Yritysprofiili-näkymä (yhdistää perustiedot + viimeisin tilinpäätös)
CREATE VIEW v_company_profile AS
SELECT
    c.*,
    fs.fiscal_year AS latest_fiscal_year,
    fs.revenue AS latest_revenue,
    fs.net_income AS latest_profit,
    fs.profit_margin AS latest_profit_margin,
    fs.equity_ratio AS latest_equity_ratio,
    fs.revenue_change_pct,
    (SELECT COUNT(*) FROM contract_awards ca WHERE ca.supplier_company_id = c.id) AS won_contracts,
    (SELECT COALESCE(SUM(ca.contract_value), 0) FROM contract_awards ca WHERE ca.supplier_company_id = c.id) AS total_contract_value,
    (SELECT COUNT(*) FROM signals s WHERE s.company_id = c.id AND s.event_date >= NOW() - INTERVAL '30 days') AS recent_signals
FROM companies c
LEFT JOIN LATERAL (
    SELECT * FROM financial_statements
    WHERE company_id = c.id
    ORDER BY fiscal_year DESC
    LIMIT 1
) fs ON TRUE;

-- Hankintayksikköprofiilin yhteenveto
CREATE VIEW v_buyer_summary AS
SELECT
    pb.*,
    (SELECT COUNT(*) FROM procurement_notices pn WHERE pn.buyer_id = pb.id AND pn.status IN ('OPEN', 'CLOSING')) AS active_notices,
    (SELECT COUNT(*) FROM procurement_notices pn WHERE pn.buyer_id = pb.id AND pn.publish_date >= DATE_TRUNC('year', NOW())) AS notices_this_year,
    (SELECT COALESCE(SUM(pn.estimated_value), 0) FROM procurement_notices pn WHERE pn.buyer_id = pb.id AND pn.publish_date >= DATE_TRUNC('year', NOW())) AS value_this_year,
    (SELECT COUNT(*) FROM framework_agreements fa WHERE fa.buyer_id = pb.id AND fa.end_date >= NOW()) AS active_frameworks,
    (SELECT COUNT(*) FROM framework_agreements fa WHERE fa.buyer_id = pb.id AND fa.end_date BETWEEN NOW() AND NOW() + INTERVAL '12 months') AS expiring_frameworks
FROM public_buyers pb;

-- Hankinta-analytiikka CPV-kategorioittain (kuluva vuosi)
CREATE VIEW v_procurement_by_cpv AS
SELECT
    cpv_category,
    COUNT(*) AS notice_count,
    SUM(estimated_value) AS total_value,
    AVG(estimated_value) AS avg_value,
    COUNT(*) FILTER (WHERE status IN ('OPEN', 'CLOSING')) AS open_count
FROM procurement_notices
WHERE publish_date >= DATE_TRUNC('year', NOW())
GROUP BY cpv_category
ORDER BY total_value DESC NULLS LAST;


-- ═══════════════════════════════════════════════════════════════
-- KOMMENTTI: Tietokannan koko arvioitu:
-- ~400 000 yritystä (YTJ), ~2M tilinpäätösriviä,
-- ~50 000 hankintailmoitusta/vuosi, ~300 hankintayksikköä,
-- ~500 000 sopimusriviä. Yhteensä ~10-20 GB.
-- ═══════════════════════════════════════════════════════════════
