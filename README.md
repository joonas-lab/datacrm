# DataCRM Backend

Suomalainen yritystieto- ja julkisten hankintojen CRM-järjestelmä.

## Arkkitehtuuri

```
datacrm-backend/
├── app/
│   ├── main.py                 # FastAPI-sovellus
│   ├── api/
│   │   ├── companies.py        # /api/v1/companies — Yritystiedot
│   │   ├── procurement.py      # /api/v1/procurement — Hankintailmoitukset
│   │   ├── buyers.py           # /api/v1/buyers — Hankintayksiköt
│   │   └── analytics.py        # /api/v1/analytics — Dashboard & tilastot
│   ├── models/
│   │   ├── database.py         # SQLAlchemy ORM-mallit (20 taulua)
│   │   └── schemas.py          # Pydantic API-skeemat
│   ├── services/               # Liiketoimintalogiikka (tuleva)
│   └── db/
│       └── session.py          # Tietokantayhteys (async)
├── migrations/
│   └── 001_initial_schema.sql  # PostgreSQL-skeema (20 taulua + näkymät)
├── scripts/
│   └── seed.py                 # Testidatan populointi
├── docker-compose.yml          # PostgreSQL + FastAPI
├── Dockerfile
└── requirements.txt
```

## Käynnistys

```bash
# Docker (suositeltu)
docker compose up -d

# Populoi testidata
docker compose exec api python -m scripts.seed

# API käytettävissä: http://localhost:8000
# Swagger docs:     http://localhost:8000/docs
```

## Tietokanta (20 taulua)

### Yritykset
| Taulu | Lähde | Kuvaus |
|-------|-------|--------|
| `companies` | YTJ/PRH | Yrityksen perustiedot, rekisterit, sijainti |
| `financial_statements` | PRH XBRL, Vero | Tilinpäätökset, tunnusluvut (5+ vuotta) |
| `people` | PRH | Henkilöt / päätöksentekijät |
| `company_roles` | PRH | Henkilön roolit yrityksissä |
| `ownership` | PRH | Omistussuhteet, konsernirakenne |
| `domains` | Traficom | .fi-verkkotunnukset |
| `technologies` | Verkkoanalyysi | Teknologiapino (Wappalyzer) |
| `ip_rights` | PRH | Patentit ja tavaramerkit |
| `vehicles` | Traficom | Ajoneuvorekisteri |
| `signals` | Uutiset, rekisterit | Reaaliaikaiset signaalit |

### Julkiset hankinnat
| Taulu | Lähde | Kuvaus |
|-------|-------|--------|
| `public_buyers` | HILMA, DVV | Hankintayksiköt (kunnat, valtio, HVA:t) |
| `procurement_notices` | HILMA AVP, TED | Hankintailmoitukset, CPV, arvot |
| `procurement_lots` | HILMA | Hankinnan osat/erät |
| `contract_awards` | HILMA | Sopimuksen myönnöt, voittajat |
| `spend_data` | Handata | Ostolaskudata (toteutuneet ostot) |
| `framework_agreements` | HILMA, Hansel | Puitesopimukset |
| `buyer_spending_categories` | Handata | Ostokategoriat per hankintayksikkö |
| `buyer_top_suppliers` | Handata, HILMA | Top-toimittajat per hankintayksikkö |

### Tukitaulut
| Taulu | Kuvaus |
|-------|--------|
| `cpv_codes` | CPV-koodisto (EU-hankintanumikkeisto) |
| `bid_participation` | Tarjousosallistumiset |
| `data_imports` | Datan tuontiloki |

## API-endpointit

### Yritykset (`/api/v1/companies`)
```
GET  /                          Listaa yritykset (haku, suodatus, sivutus)
GET  /{id}                      Yrityksen täysi profiili
GET  /by-business-id/{ytunnus}  Haku Y-tunnuksella
POST /                          Luo uusi yritys
GET  /{id}/financials           Tilinpäätökset
GET  /{id}/signals              Signaalit
GET  /{id}/contracts            Voitetut julkiset sopimukset
```

### Hankintailmoitukset (`/api/v1/procurement`)
```
GET  /                          Listaa ilmoitukset (haku, suodatus, sivutus)
GET  /open                      Avoimet ilmoitukset
GET  /closing-soon              Pian sulkeutuvat
GET  /{id}                      Ilmoituksen täysi profiili
GET  /by-hilma/{hilma_id}       Haku HILMA-tunnisteella
GET  /{id}/awards               Sopimuksen myönnöt
GET  /{id}/matching-suppliers   AI-matchaus: sopivat toimittajat
```

### Hankintayksiköt (`/api/v1/buyers`)
```
GET  /                          Listaa hankintayksiköt
GET  /{id}                      Täysi profiili + kategoriat + toimittajat
GET  /{id}/notices              Hankintayksikön ilmoitukset
GET  /{id}/frameworks           Puitesopimukset
```

### Analytiikka (`/api/v1/analytics`)
```
GET  /dashboard                 Päädasboardin yhteenvetotilastot
GET  /public-dashboard          Julkisen sektorin dashboard (kaikki yhdessä)
GET  /procurement/cpv-stats     CPV-kategoriatilastot
GET  /procurement/region-stats  Aluetilastot
```

## Hakuparametrit

### Yrityshaku
- `q` — Tekstihaku (nimi, Y-tunnus, toimiala, paikkakunta)
- `city` — Paikkakunta
- `industry_code` — TOL 2008 -koodi
- `min_revenue` / `max_revenue` — Liikevaihto (sentit)
- `min_employees` — Henkilöstö
- `credit_rating` — Luottoluokitus (AAA, AA+, A- jne.)
- `sort_by` — name, revenue, employees, updated_at
- `page` / `page_size` — Sivutus

### Hankintahaku
- `q` — Tekstihaku
- `status` — OPEN, CLOSING, CLOSED, AWARDED, CANCELLED
- `buyer_type` — KUNTA, VALTIO, HYVINVOINTIALUE, YHTEISHANKINTAYKSIKKO
- `cpv_main` — CPV-pääkoodi
- `cpv_category` — Yksinkertaistettu kategoria
- `region` — Alue
- `min_value` / `max_value` — Ennakoitu arvo
- `threshold_type` — EU, NATIONAL, SMALL
- `sort_by` — publish_date, deadline, estimated_value

## Datalähteet

| Lähde | Tyyppi | Prioriteetti |
|-------|--------|-------------|
| YTJ/PRH API | Ilmainen REST | 🔴 Kriittinen |
| HILMA AVP Read API | Ilmainen REST | 🔴 Kriittinen |
| PRH XBRL tilinpäätökset | Ilmainen REST | 🔴 Kriittinen |
| Verohallinto CSV | Ilmainen | 🟡 Korkea |
| TED eForms API | Ilmainen REST | 🟡 Korkea |
| Traficom .fi-tunnukset | Ilmainen | 🟡 Korkea |
| Handata.fi | Ilmainen | 🟡 Korkea |
| Tilastokeskus PxWeb | Ilmainen REST | 🟢 Keskitaso |
| Asiakastieto/Enento | Kaupallinen | 🟢 Keskitaso |

## AI / GenAI Layer

### Arkkitehtuuri

```
Claude API (Sonnet)
    ├── Tiivistelmät (hankintailmoitukset, yritykset, ostajat)
    ├── Toimialaluokittelu (700+ segmenttiä)
    └── Matchaus-analyysi (perustelut top-matcheille)

Voyage AI / Embeddings (1024-dim)
    ├── Yritysprofiilien vektorointi
    ├── Hankintailmoitusten vektorointi
    ├── Toimialasegmenttien vektorointi
    └── pgvector HNSW -indeksit

pgvector (PostgreSQL)
    ├── Semanttinen yrityshaku
    ├── Semanttinen hankintahaku
    ├── Yritys↔hankinta -matchaus
    └── Toimialavektorimatchaus
```

### AI-endpointit (`/api/v1/ai`)

**Semanttinen haku:**
```
GET /search/companies?q=tamperelaisia IT-konsultteja      Yrityshaku luonnollisella kielellä
GET /search/notices?q=terveydenhuollon IT-järjestelmiä     Hankintahaku luonnollisella kielellä
```

**Älykäs matchaus (4-signaalin pisteytys):**
```
GET /match/notice/{id}/suppliers        Sopivimmat toimittajat hankinnalle
GET /match/company/{id}/notices         Sopivimmat hankinnat yritykselle
```
Pisteytys: vektori 40% + CPV 25% + historia 20% + koko 15%

**AI-tiivistelmät (Claude):**
```
POST /summarize/notice/{id}             Hankintailmoituksen tiivistelmä + vaatimukset + avainsanat
POST /summarize/company/{id}            Yritysanalyysi + markkinapositio + riskit
POST /summarize/buyer/{id}              Ostajaprofiilin strateginen analyysi + myyntimahdollisuudet
```

**Toimialaluokittelu (Claude + embeddings):**
```
POST /classify/company/{id}             Luokittele yritys 700+ segmenttiin (dual: LLM + vektori)
POST /classify/batch                    Batch-luokittelu puuttuville
GET  /classify/segments                 Listaa segmentit hierarkkisesti
```

**Hallinta:**
```
POST /embeddings/generate               Generoi puuttuvat embeddings (batch)
POST /embeddings/company/{id}           Päivitä yksittäinen embedding
POST /setup/seed-segments               Alusta toimialasegmentit
GET  /costs                             AI-kustannusseuranta (tokenit, USD, kattavuus)
```

### Toimialaluokittelu

Hierarkkinen malli: **pääluokat → alaluokat → mikrosegmentit**

Esimerkkejä:
```
ICT & Software
  ├── SaaS — toiminnanohjaus (SAAS_ERP)
  ├── SaaS — asiakkuudenhallinta (SAAS_CRM)
  ├── Kyberturvallisuus (CYBERSECURITY)
  ├── Tekoäly ja koneoppiminen (AI_ML)
  └── Pilvi-infrastruktuuri (CLOUD_INFRA)
Manufacturing
  ├── Metsäkoneet (FORESTRY_MACHINES)
  ├── Hissit ja liukuportaat (ELEVATORS_ESCALATORS)
  └── Sähköajoneuvot (ELECTRIC_VEHICLES)
Healthcare
  ├── Työterveyspalvelut (OCCUPATIONAL_HEALTH)
  ├── Terveysteknologia (HEALTHTECH)
  └── Laboratoriopalvelut (LAB_SERVICES)
```

Luokittelu yhdistää Claude-analyysin (kontekstuaalinen ymmärrys) ja embedding-matchauksen (skaalautuvuus). Kun molemmat menetelmät löytävät saman segmentin, luottamuspisteet nousevat.

### Kustannusseuranta

Kaikki AI-operaatiot logitetaan `ai_task_log`-tauluun:
- Tokenit (input/output per kutsu)
- Kustannusarvio USD
- Vasteaika (ms)
- Onnistumis/virhestatus

`GET /api/v1/ai/costs` palauttaa yhteenvedon: kustannukset tehtävätyypeittäin, embedding-kattavuus kaikille entiteeteille.
