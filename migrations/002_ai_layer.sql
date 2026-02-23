-- ═══════════════════════════════════════════════════════════════
-- DataCRM — Migration 002: AI/GenAI Layer
-- pgvector, embedding-sarakkeet, vektori-indeksit
-- ═══════════════════════════════════════════════════════════════

-- 1. pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- ═══════════════════════════════════════════════════════════════
-- 2. EMBEDDING-SARAKKEET
-- Voyage AI / Claude embeddings: 1024-ulotteinen vektori
-- (Anthropic Voyager embeddings tai OpenAI ada-002 1536-dim)
-- Käytetään 1024-dim oletuksena
-- ═══════════════════════════════════════════════════════════════

-- Yritysten profiilivektorit (semanttinen haku + matchaus)
ALTER TABLE companies
    ADD COLUMN IF NOT EXISTS embedding vector(1024),
    ADD COLUMN IF NOT EXISTS embedding_text TEXT,          -- Teksti josta embedding generoitu
    ADD COLUMN IF NOT EXISTS embedding_updated_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS ai_summary TEXT,              -- Claude-generoitu yritysyhteenveto
    ADD COLUMN IF NOT EXISTS ai_industry_description TEXT;  -- AI-toimialakuvaus

-- Hankintailmoitusten vektorit (matchaus + semanttinen haku)
ALTER TABLE procurement_notices
    ADD COLUMN IF NOT EXISTS embedding vector(1024),
    ADD COLUMN IF NOT EXISTS embedding_text TEXT,
    ADD COLUMN IF NOT EXISTS embedding_updated_at TIMESTAMPTZ;
    -- ai_summary ja ai_keywords jo olemassa skeemassa

-- Hankintayksiköiden profiilivektorit
ALTER TABLE public_buyers
    ADD COLUMN IF NOT EXISTS embedding vector(1024),
    ADD COLUMN IF NOT EXISTS embedding_text TEXT,
    ADD COLUMN IF NOT EXISTS embedding_updated_at TIMESTAMPTZ;


-- ═══════════════════════════════════════════════════════════════
-- 3. VEKTORI-INDEKSIT (HNSW — nopea likimääräinen lähimmän naapurin haku)
-- ═══════════════════════════════════════════════════════════════

-- HNSW-indeksit kosinisamankaltaisuudelle
CREATE INDEX IF NOT EXISTS idx_companies_embedding
    ON companies USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_notices_embedding
    ON procurement_notices USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_buyers_embedding
    ON public_buyers USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);


-- ═══════════════════════════════════════════════════════════════
-- 4. AI-TOIMIALALUOKITTELU (700+ segmenttiä)
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS ai_industry_segments (
    id              SERIAL PRIMARY KEY,
    segment_code    VARCHAR(20) UNIQUE NOT NULL,          -- "SAAS_HR", "FINTECH_PAYMENTS" jne.
    segment_name_fi VARCHAR(300) NOT NULL,
    segment_name_en VARCHAR(300),
    parent_code     VARCHAR(20) REFERENCES ai_industry_segments(segment_code),
    level           INTEGER DEFAULT 0,                    -- 0=pää, 1=ala, 2=mikro
    description     TEXT,
    keywords        JSONB DEFAULT '[]',                   -- Avainsanat matchaukseen
    embedding       vector(1024),                         -- Segmentin embedding
    tol_mappings    JSONB DEFAULT '[]',                   -- Vastaavat TOL-koodit
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_segments_code ON ai_industry_segments(segment_code);
CREATE INDEX IF NOT EXISTS idx_ai_segments_parent ON ai_industry_segments(parent_code);
CREATE INDEX IF NOT EXISTS idx_ai_segments_embedding
    ON ai_industry_segments USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- Yrityksen AI-toimialaluokitukset (many-to-many)
CREATE TABLE IF NOT EXISTS company_ai_industries (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    segment_code    VARCHAR(20) NOT NULL REFERENCES ai_industry_segments(segment_code),
    confidence      DECIMAL(5, 2) NOT NULL,               -- 0-100
    source          VARCHAR(50) DEFAULT 'CLAUDE_API',     -- CLAUDE_API, EMBEDDING_MATCH, MANUAL
    classified_at   TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, segment_code)
);

CREATE INDEX IF NOT EXISTS idx_company_ai_ind_company ON company_ai_industries(company_id);
CREATE INDEX IF NOT EXISTS idx_company_ai_ind_segment ON company_ai_industries(segment_code);
CREATE INDEX IF NOT EXISTS idx_company_ai_ind_confidence ON company_ai_industries(confidence DESC);


-- ═══════════════════════════════════════════════════════════════
-- 5. AI-TEHTÄVÄLOKI (AI Task Log)
-- Seuranta kaikista AI-operaatioista
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS ai_task_log (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_type       VARCHAR(50) NOT NULL,                 -- EMBEDDING, SUMMARY, CLASSIFICATION, MATCH
    entity_type     VARCHAR(50) NOT NULL,                 -- COMPANY, NOTICE, BUYER
    entity_id       UUID NOT NULL,
    model           VARCHAR(100),                         -- claude-sonnet-4-20250514, voyage-3 jne.
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    cost_estimate   DECIMAL(10, 6),                       -- USD
    duration_ms     INTEGER,
    status          VARCHAR(20) DEFAULT 'COMPLETED',      -- COMPLETED, FAILED, PENDING
    error_message   TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_log_type ON ai_task_log(task_type);
CREATE INDEX IF NOT EXISTS idx_ai_log_entity ON ai_task_log(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_ai_log_created ON ai_task_log(created_at DESC);


-- ═══════════════════════════════════════════════════════════════
-- 6. MATCHAUS-TULOKSET (Cached AI Matches)
-- Välimuistitetut yritys↔hankinta -matchaukset
-- ═══════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS ai_match_results (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    notice_id       UUID NOT NULL REFERENCES procurement_notices(id) ON DELETE CASCADE,
    
    -- Pisteet
    vector_score    DECIMAL(6, 4),                        -- Kosinisamankaltaisuus (0-1)
    cpv_score       DECIMAL(6, 4),                        -- CPV-koodimatchaus
    history_score   DECIMAL(6, 4),                        -- Aiemmat voitot samasta CPV:stä
    size_score      DECIMAL(6, 4),                        -- Koko suhteessa hankintaan
    combined_score  DECIMAL(6, 4) NOT NULL,               -- Painotettu kokonaispisteet
    
    -- AI-analyysi
    match_reasoning TEXT,                                  -- Claude-selitys miksi sopii
    strengths       JSONB DEFAULT '[]',                   -- Vahvuudet
    weaknesses      JSONB DEFAULT '[]',                   -- Heikkoudet
    
    computed_at     TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(company_id, notice_id)
);

CREATE INDEX IF NOT EXISTS idx_match_company ON ai_match_results(company_id);
CREATE INDEX IF NOT EXISTS idx_match_notice ON ai_match_results(notice_id);
CREATE INDEX IF NOT EXISTS idx_match_score ON ai_match_results(combined_score DESC);


-- ═══════════════════════════════════════════════════════════════
-- 7. HYÖDYLLISIÄ AI-NÄKYMIÄ
-- ═══════════════════════════════════════════════════════════════

-- Top matches per notice
CREATE OR REPLACE VIEW v_notice_top_matches AS
SELECT
    m.notice_id,
    pn.title AS notice_title,
    pn.buyer_name,
    pn.estimated_value,
    m.company_id,
    c.name AS company_name,
    c.business_id,
    c.city,
    c.industry_label,
    m.combined_score,
    m.vector_score,
    m.match_reasoning
FROM ai_match_results m
JOIN procurement_notices pn ON pn.id = m.notice_id
JOIN companies c ON c.id = m.company_id
WHERE pn.status IN ('OPEN', 'CLOSING')
ORDER BY m.notice_id, m.combined_score DESC;

-- AI cost tracking summary
CREATE OR REPLACE VIEW v_ai_cost_summary AS
SELECT
    task_type,
    DATE(created_at) AS day,
    COUNT(*) AS tasks,
    SUM(input_tokens) AS total_input_tokens,
    SUM(output_tokens) AS total_output_tokens,
    SUM(cost_estimate) AS total_cost_usd
FROM ai_task_log
WHERE status = 'COMPLETED'
GROUP BY task_type, DATE(created_at)
ORDER BY day DESC, task_type;
