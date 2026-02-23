# DataCRM — Kehitysopas

Vaiheittainen ohje kehitysympäristön pystyttämiseen: Git + GitHub, VS Code, Claude Code ja Docker.

---

## 1. Esivaatimukset

Asenna nämä ennen aloitusta:

| Työkalu | Versio | Asennus |
|---------|--------|---------|
| **Git** | 2.40+ | `git --version` (tarkista) |
| **Docker Desktop** | 4.x | [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/) |
| **VS Code** | latest | [code.visualstudio.com](https://code.visualstudio.com/) |
| **Python** | 3.11+ | `python3 --version` (tarvitaan vain lokaaliin kehitykseen) |
| **Node.js** | 20+ | [nodejs.org](https://nodejs.org/) (tarvitaan Claude Code CLI:lle) |

---

## 2. GitHub-repositorion luonti

### 2a. Luo repo GitHubissa

1. Mene [github.com/new](https://github.com/new)
2. Asetukset:
   - **Repository name**: `datacrm`
   - **Visibility**: Private (suositeltu)
   - **ÄLÄÄ** lisää README:tä, .gitignorea tai lisenssiä (ne tulevat projektin mukana)
3. Klikkaa **Create repository**

### 2b. Alusta lokaali repo ja pushaa

```bash
# Navigoi projektikansioon (lataa tiedostot claude.ai:sta ensin)
cd datacrm-backend

# Alusta Git
git init
git branch -M main

# Ensimmäinen commit
git add .
git commit -m "feat: initial DataCRM backend + AI layer

- FastAPI backend (5 router-moduulia, ~30 endpointia)
- PostgreSQL schema (20+ taulua) + pgvector AI layer
- AI services: embeddings, matching, summarization, classification
- Claude API integration (Sonnet)
- Docker Compose development environment
- Seed script with Finnish test data"

# Yhdistä GitHubiin (korvaa omalla URL:llä)
git remote add origin https://github.com/SINUN_KÄYTTÄJÄ/datacrm.git
git push -u origin main
```

### 2c. Branch-strategia

```bash
# Uusi ominaisuus
git checkout -b feature/ytj-integration
# ... kehitä ...
git add .
git commit -m "feat: YTJ API integration for company data"
git push -u origin feature/ytj-integration
# → Tee Pull Request GitHubissa

# Muita esimerkkejä:
git checkout -b feature/hilma-api
git checkout -b feature/react-frontend
git checkout -b fix/matching-score-calculation
```

---

## 3. VS Code -asetukset

### 3a. Avaa projekti

```bash
code datacrm-backend
```

### 3b. Asenna suositellut extensiot

VS Code kysyy automaattisesti extensioista (`.vscode/extensions.json`). Klikkaa **Install All**.

Kriittiset extensiot:
- **Python** + **Pylance** — Python-tuki
- **Ruff** — linter + formatter
- **Docker** — Docker-integraatio
- **REST Client** — API-testaus VS Codessa
- **GitLens** — Git-historia ja blame
- **Claude Code** — AI-avusteinen kehitys

### 3c. Muut VS Code -asetukset

Projektin `.vscode/`-kansio sisältää valmiiksi:
- `settings.json` — Python-asetukset, Ruff, tiedostosuodattimet
- `launch.json` — Debug-profiilit (FastAPI, Seed, Pytest, Docker)
- `tasks.json` — Pikanäppäinkäyttöiset tehtävät
- `extensions.json` — Suositellut extensiot

**Debug-profiilit** (F5 tai Run-valikko):
- **FastAPI (uvicorn)** — Käynnistä lokaali dev-serveri debuggerilla
- **Seed Database** — Aja seed-skripti debuggerilla
- **Pytest** — Aja testit debuggerilla
- **Docker: FastAPI** — Attach debugger Docker-konttiin

**Tasks** (Ctrl+Shift+P → "Run Task"):
- Docker: Käynnistä/Sammuta/Rebuild
- DB: Seed/Reset/psql shell
- AI: Generoi embeddings / Alusta segmentit
- Python: Testit / Lint

---

## 4. Kehitysympäristön käynnistys

### 4a. Ympäristömuuttujat

```bash
# Kopioi template
cp .env.example .env

# Muokkaa .env — lisää vähintään:
# ANTHROPIC_API_KEY=sk-ant-xxxxx  (AI-ominaisuudet)
```

### 4b. Käynnistä Docker

```bash
# Kaikki ylös (PostgreSQL + pgvector + FastAPI)
make up
# tai: docker compose up -d

# Tarkista status
docker compose ps

# Odota ~10s, sitten:
make health
# → {"status": "ok"}
```

### 4c. Populoi testidata

```bash
make seed
# → 10 yritystä, 8 hankintayksikköä, 10 ilmoitusta, signaalit

# Alusta AI-kerros
make ai-setup
# → Toimialasegmentit + embeddings
```

### 4d. Testaa

```bash
# Avaa selaimessa:
# http://localhost:8000/docs  — Swagger UI (kaikki endpointit)
# http://localhost:8000/      — API info

# Tai käytä VS Code REST Client:
# Avaa tests/api.http → klikkaa "Send Request" pyyntöjen yläpuolella
```

---

## 5. Claude Code -integraatio

Claude Code on komentorivipohjainen AI-kehitystyökalu joka ymmärtää koko codebasen.

### 5a. Asennus

```bash
# Asenna globaalisti
npm install -g @anthropic-ai/claude-code

# Tarkista
claude --version
```

### 5b. Käyttöönotto projektissa

```bash
# Navigoi projektiin
cd datacrm-backend

# Käynnistä Claude Code
claude

# Claude lukee automaattisesti CLAUDE.md-tiedoston
# ja ymmärtää projektin rakenteen.
```

### 5c. Esimerkkikäyttö

```
# Claude Code -sessiossa:

> Lisää uusi endpoint joka hakee yrityksen kaikki puitesopimukset

> Tee YTJ API -integraatio joka hakee yrityksen perustiedot Y-tunnuksella

> Paranna matching-algoritmia: lisää maantieteellinen etäisyys pisteytystekijäksi

> Kirjoita pytest-testit companies API:lle

> Lisää HILMA AVP webhook-tuki reaaliaikaisille ilmoituspäivityksille
```

Claude Code:
- Lukee `CLAUDE.md`:n ja ymmärtää konventiot
- Näkee koko koodipohjan ja voi muokata useita tiedostoja kerralla
- Osaa ajaa komentoja (testit, Docker, curl)
- Tekee commitit pyydettäessä

### 5d. CLAUDE.md

`CLAUDE.md` on projektin juuressa ja sisältää:
- Projektin kuvaus ja tarkoitus
- Tech stack ja arkkitehtuuri
- Tiedostorakenne
- Konventiot (rahayksiköt sentteinä, UUID:t, Y-tunnusmuoto)
- Kehityskomennot

Claude Code lukee tämän automaattisesti jokaisessa sessiossa.

---

## 6. Työnkulku (Development Workflow)

### Päivittäinen kehitys

```bash
# 1. Käynnistä ympäristö
make up

# 2. Avaa VS Code
code .

# 3. Tee muutoksia...

# 4. Testaa
make test
make lint

# 5. Commit
git add .
git commit -m "feat: lisätty hankintailmoitusten suodatus alueittain"

# 6. Push
git push
```

### Uuden ominaisuuden kehitys

```bash
# 1. Luo branch
git checkout -b feature/hilma-realtime

# 2. Kehitä (VS Code + Claude Code)
claude  # "Tee HILMA webhook endpoint joka vastaanottaa uusia ilmoituksia"

# 3. Testaa
make test

# 4. Commit ja push
git add .
git commit -m "feat: HILMA webhook for real-time notice updates"
git push -u origin feature/hilma-realtime

# 5. Tee Pull Request GitHubissa
# 6. Review + merge main-branchiin
```

### Tietokantamuutokset

```bash
# 1. Luo uusi migraatiotiedosto
# migrations/003_uusi_muutos.sql

# 2. Päivitä myös ORM-malli
# app/models/database.py

# 3. Resetoi dev-DB
make reset   # ⚠️ tuhoaa kaiken datan

# 4. Testaa
make health
make seed
```

---

## 7. Hyödyllisiä komentoja

```bash
# ─── Docker ────────────────────────────────
make up              # Käynnistä
make down            # Sammuta
make build           # Rebuild
make logs            # API-logit
make logs-db         # DB-logit

# ─── Database ──────────────────────────────
make seed            # Populoi testidataa
make db-shell        # psql-shell
make reset           # Tuhoaa ja luo uudelleen

# ─── AI ────────────────────────────────────
make ai-setup        # Segmentit + embeddings
make ai-costs        # Kustannusraportti

# ─── Kehitys ──────────────────────────────
make test            # Pytest
make lint            # Ruff check
make format          # Ruff format
make health          # API health check

# ─── Git ───────────────────────────────────
git log --oneline -20           # Viimeiset 20 committia
git diff --stat                 # Muutokset
git stash                       # Tallenna väliaikaisesti
git stash pop                   # Palauta

# ─── psql (DB-shellissä) ──────────────────
\dt                              # Listaa taulut
\d companies                     # Taulun rakenne
SELECT count(*) FROM companies;  # Rivimäärä
SELECT * FROM v_open_procurements LIMIT 5;  # Avoimet hankinnat
```

---

## 8. Projektin seuraavat vaiheet

| # | Ominaisuus | Prioriteetti |
|---|-----------|-------------|
| 1 | YTJ API -integraatio (400k yritystä) | 🔴 Kriittinen |
| 2 | HILMA AVP Read API -integraatio | 🔴 Kriittinen |
| 3 | React-frontend (yhdistä olemassaolevaan dashboardiin) | 🔴 Kriittinen |
| 4 | PRH XBRL tilinpäätökset | 🟡 Korkea |
| 5 | Verohallinto-data | 🟡 Korkea |
| 6 | Celery-taustatyöt (data collection) | 🟡 Korkea |
| 7 | Alembic-migraatiot (tuotantokäyttöön) | 🟢 Keskitaso |
| 8 | Testikattavuus (pytest) | 🟢 Keskitaso |
| 9 | CI/CD (GitHub Actions) | 🟢 Keskitaso |
| 10 | Tuotantodeploy (AWS/Azure) | 🟢 Tuleva |
