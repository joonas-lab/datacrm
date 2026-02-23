# DataCRM — Asennusopas vaihe vaiheelta

Tämä opas kattaa koko kehitysympäristön pystytyksen alusta loppuun.
Jokainen komento on selitetty ja kerrotaan missä se ajetaan.

---

## VAIHE 0: Esivaatimukset (asenna kerran)

Nämä tarvitset koneellesi ennen aloitusta. Jos jokin on jo asennettu, siirry eteenpäin.

### 0.1 Git

**Tarkista onko asennettu:**
```bash
git --version
```
Jos tulostaa version (esim. `git version 2.43.0`), Git on kunnossa.

**Jos ei ole asennettu:**
- **Windows**: Lataa [git-scm.com/download/win](https://git-scm.com/download/win), asenna oletusasetuksilla
- **Mac**: `xcode-select --install` (tai `brew install git`)
- **Linux**: `sudo apt install git`

**Konfiguroi Git (aja kerran):**
```bash
git config --global user.name "Sinun Nimesi"
git config --global user.email "sinun@email.com"
```

### 0.2 Docker Desktop

**Tarkista:**
```bash
docker --version
docker compose version
```

**Jos ei ole asennettu:**
1. Mene [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/)
2. Lataa omalle käyttöjärjestelmällesi (Windows/Mac/Linux)
3. Asenna ja käynnistä Docker Desktop
4. Odota kunnes Docker-ikoni taskbarissa näyttää "running"

### 0.3 VS Code

**Lataa ja asenna:**
[code.visualstudio.com](https://code.visualstudio.com/)

### 0.4 Node.js (tarvitaan Claude Code -työkalulle)

**Tarkista:**
```bash
node --version
```
Pitää olla 18+ (suositus 20+).

**Jos ei ole asennettu:**
- Lataa [nodejs.org](https://nodejs.org/) (LTS-versio)

---

## VAIHE 1: Lataa projektin tiedostot

### 1.1 Lataa tiedostot claude.ai:sta

1. Lataa `datacrm-backend`-kansio claude.ai:n chattiin liitetyistä tiedostoista
2. Pura tiedostot haluamaasi sijaintiin, esimerkiksi:
   - **Windows**: `C:\Users\sinun\Projects\datacrm`
   - **Mac/Linux**: `~/Projects/datacrm`

### 1.2 Tarkista kansiorakenne

Avaa terminal/komentorivi ja navigoi kansioon:

```bash
# Mac/Linux:
cd ~/Projects/datacrm

# Windows (PowerShell):
cd C:\Users\sinun\Projects\datacrm
```

Tarkista että rakenne näyttää tältä:
```bash
ls -la
```

Pitäisi näkyä ainakin:
```
.editorconfig
.env.example
.gitignore
.vscode/
CLAUDE.md
Dockerfile
KEHITYSOPAS.md
Makefile
README.md
app/
docker-compose.yml
migrations/
pyproject.toml
requirements.txt
scripts/
tests/
```

---

## VAIHE 2: Ympäristömuuttujat

### 2.1 Kopioi .env-pohja

**Missä:** Terminaalissa, projektin juurikansiossa (`datacrm`)

```bash
cp .env.example .env
```

### 2.2 Muokkaa .env-tiedostoa

Avaa `.env` tekstieditorilla:

```bash
# Mac/Linux:
nano .env

# Tai VS Codella:
code .env
```

Muokkaa nämä rivit:

```env
# PAKOLLINEN AI-ominaisuuksille:
# Hanki avain: https://console.anthropic.com/ → API Keys → Create Key
ANTHROPIC_API_KEY=sk-ant-xxxxx-sinun-avaimesi-tähän

# VALINNAINEN (embeddings):
# Hanki avain: https://www.voyageai.com/
# Jos jätät tyhjäksi, käyttää dev-pseudo-embeddings (riittää testaukseen)
VOYAGE_API_KEY=

# Nämä voit jättää oletusarvoihin:
DATABASE_URL=postgresql+asyncpg://datacrm:datacrm@localhost:5432/datacrm
CLAUDE_MODEL=claude-sonnet-4-20250514
```

Tallenna ja sulje.

> **Huom:** Jos sinulla ei ole Anthropic API -avainta vielä, voit silti jatkaa
> — kaikki muu toimii, vain AI-tiivistelmät ja -luokittelu eivät toimi.

---

## VAIHE 3: Git-repositorio ja GitHub

### 3.1 Luo repositorio GitHubissa

1. Avaa selain → [github.com/new](https://github.com/new)
2. Kirjaudu sisään
3. Täytä:
   - **Repository name**: `datacrm`
   - **Description**: `Yritystieto- ja julkisten hankintojen CRM`
   - **Visibility**: `Private` ✅
   - **ÄLÄ** ruksaa "Add a README file"
   - **ÄLÄ** ruksaa "Add .gitignore"
   - **ÄLÄ** valitse lisenssiä
4. Klikkaa **Create repository**
5. GitHub näyttää sivun jossa on URL muodossa:
   `https://github.com/SINUN-KÄYTTÄJÄ/datacrm.git`
   → **Kopioi tämä URL talteen**

### 3.2 Alusta lokaali Git-repositorio

**Missä:** Terminaalissa, projektin juurikansiossa

```bash
# Alusta Git tähän kansioon
git init

# Nimeä pääbranch "main"
git branch -M main
```

### 3.3 Tee ensimmäinen commit

```bash
# Lisää kaikki tiedostot versionhallintaan
git add .

# Tee commit
git commit -m "feat: initial DataCRM backend + AI layer

- FastAPI backend (5 router-moduulia, ~30 endpointia)
- PostgreSQL schema (20+ taulua) + pgvector AI layer
- AI: embeddings, matching, summarization, classification
- Docker Compose development environment
- Finnish test data seed script"
```

### 3.4 Yhdistä GitHubiin ja pushaa

```bash
# Yhdistä lokaali repo GitHubiin (korvaa URL omallasi!)
git remote add origin https://github.com/SINUN-KÄYTTÄJÄ/datacrm.git

# Pushaa koodi GitHubiin
git push -u origin main
```

Jos GitHub kysyy tunnuksia:
- **Username**: GitHub-käyttäjänimesi
- **Password**: GitHub Personal Access Token (ei salasana!)
  - Luo token: GitHub → Settings → Developer settings → Personal access tokens → Generate new token
  - Valitse scope: `repo`

### 3.5 Tarkista

Avaa selain → `https://github.com/SINUN-KÄYTTÄJÄ/datacrm`
→ Sinun pitäisi nähdä kaikki tiedostot siellä.

---

## VAIHE 4: VS Code -asetukset

### 4.1 Avaa projekti VS Codessa

**Missä:** Terminaalissa, projektin juurikansiossa

```bash
code .
```

Tai: Avaa VS Code → File → Open Folder → valitse `datacrm`-kansio

### 4.2 Asenna suositellut extensiot

VS Code näyttää automaattisesti ilmoituksen oikeassa alanurkassa:
> "This workspace has extension recommendations..."

Klikkaa **Install All**.

Jos ilmoitusta ei näy:
1. Avaa Extensions-paneeli (Ctrl+Shift+X / Cmd+Shift+X)
2. Kirjoita hakuun: `@recommended`
3. Klikkaa "Install" jokaisen kohdalla

**Kriittiset extensiot jotka PITÄÄ olla:**
- Python (ms-python.python)
- Pylance (ms-python.vscode-pylance)
- Docker (ms-azuretools.vscode-docker)
- REST Client (humao.rest-client)
- GitLens (eamodio.gitlens)

### 4.3 Tarkista VS Code -asetukset

Kaikki asetukset tulevat automaattisesti `.vscode/`-kansiosta:
- **settings.json** — Python, Ruff-formatter, tiedostopuut
- **launch.json** — Debug-profiilit (F5)
- **tasks.json** — Pikakomennot (Ctrl+Shift+P → "Run Task")
- **extensions.json** — Suositellut extensiot

Ei tarvitse muuttaa mitään manuaalisesti.

---

## VAIHE 5: Käynnistä kehitysympäristö

### 5.1 Varmista Docker on käynnissä

Tarkista Docker Desktopin ikoni (taskbar/menubar) → pitää näyttää "running".

Tai terminaalissa:
```bash
docker info
```
Jos tulostaa tietoa → Docker on käynnissä. Jos virhe → avaa Docker Desktop.

### 5.2 Käynnistä palvelut

**Missä:** VS Code Terminal (Ctrl+` / Cmd+`) tai erillinen terminaali, projektin juuressa

```bash
make up
```

Tai jos `make` ei ole saatavilla (Windows):
```bash
docker compose up -d
```

Tämä tekee:
1. Lataa PostgreSQL + pgvector Docker-imagen (ensimmäisellä kerralla ~200 MB)
2. Lataa Python 3.12 Docker-imagen
3. Rakentaa FastAPI-sovelluksen Docker-imagen
4. Käynnistää tietokannan
5. Ajaa SQL-migraatiot (20+ taulua + pgvector)
6. Käynnistää FastAPI-palvelimen

### 5.3 Odota ja tarkista

Odota ~15 sekuntia ensimmäisellä kerralla, sitten:

```bash
make health
```

Tai:
```bash
curl http://localhost:8000/health
```

**Odotettu tulos:**
```json
{"status": "ok"}
```

Jos ei toimi, tarkista logit:
```bash
docker compose logs api
docker compose logs db
```

### 5.4 Tarkista Swagger-dokumentaatio

Avaa selaimessa:
```
http://localhost:8000/docs
```

Näet interaktiivisen API-dokumentaation jossa kaikki ~30 endpointia.
Voit kokeilla endpointeja suoraan selaimesta.

---

## VAIHE 6: Populoi testidata

### 6.1 Aja seed-skripti

**Missä:** Terminaalissa, projektin juuressa

```bash
make seed
```

Tai:
```bash
docker compose exec api python -m scripts.seed
```

**Odotettu tuloste:**
```
🌱 Aloitetaan datan populointi...
  ✅ Yritys: Kone Oyj (0116354-4)
  ✅ Yritys: Wärtsilä Oyj (0774820-7)
  ...
  🏛️  Ostaja: Helsingin kaupunki
  🏛️  Ostaja: Turun kaupunki
  ...
  📋 Ilmoitus: Tietojärjestelmän hankinta ja ylläpito
  ...
✨ Valmis! Populoitu:
   10 yritystä + tilinpäätökset
   8 hankintayksikköä + kategoriat
   10 hankintailmoitusta
   7 signaalia
```

### 6.2 Testaa tietokannan sisältö

```bash
make db-shell
```

psql-shellissä:
```sql
-- Montako yritystä?
SELECT count(*) FROM companies;
-- → 10

-- Montako hankintailmoitusta?
SELECT count(*) FROM procurement_notices;
-- → 10

-- Avoimet hankinnat?
SELECT title, buyer_name, estimated_value FROM procurement_notices WHERE status = 'OPEN';

-- Poistu:
\q
```

### 6.3 Testaa API

```bash
# Listaa yritykset
curl http://localhost:8000/api/v1/companies | python3 -m json.tool

# Hae Gofore
curl "http://localhost:8000/api/v1/companies?q=Gofore" | python3 -m json.tool

# Avoimet hankinnat
curl http://localhost:8000/api/v1/procurement/open | python3 -m json.tool

# Dashboard
curl http://localhost:8000/api/v1/analytics/dashboard | python3 -m json.tool
```

---

## VAIHE 7: Alusta AI-kerros

### 7.1 Alusta toimialasegmentit

```bash
make ai-setup
```

Tai käsin:
```bash
# 1. Luo segmentit tietokantaan
curl -X POST http://localhost:8000/api/v1/ai/setup/seed-segments | python3 -m json.tool

# 2. Generoi embeddings kaikille entiteeteille
curl -X POST http://localhost:8000/api/v1/ai/embeddings/generate | python3 -m json.tool
```

**Odotettu tulos (seed-segments):**
```json
{ "segments_created": 52 }
```

**Odotettu tulos (embeddings):**
```json
{
  "generated": { "companies": 10, "notices": 10, "buyers": 8 },
  "message": "Generoitu embeddings: 28 entiteettiä"
}
```

### 7.2 Testaa AI-hakua

```bash
# Semanttinen yrityshaku
curl "http://localhost:8000/api/v1/ai/search/companies?q=IT-konsultteja%20Tampereella" | python3 -m json.tool

# Semanttinen hankintahaku
curl "http://localhost:8000/api/v1/ai/search/notices?q=terveydenhuollon%20tietojärjestelmiä" | python3 -m json.tool
```

### 7.3 Testaa AI-tiivistelmiä (vaatii ANTHROPIC_API_KEY)

Hae ensin ilmoituksen UUID:
```bash
curl http://localhost:8000/api/v1/procurement/open | python3 -m json.tool
# → Kopioi ensimmäisen ilmoituksen "id"-kenttä
```

Generoi tiivistelmä:
```bash
curl -X POST http://localhost:8000/api/v1/ai/summarize/notice/UUID-TÄHÄN | python3 -m json.tool
```

---

## VAIHE 8: VS Code REST Client -testaus

Tämä on vaihtoehto curl-komennoille — helpompi ja visuaalisempi.

### 8.1 Avaa testitiedosto

VS Codessa: avaa tiedosto `tests/api.http`

### 8.2 Testaa endpointeja

Näet tiedostossa paljon pyyntöjä. Jokaisen yläpuolella lukee:
```
### Avoimet ilmoitukset
GET {{api}}/procurement/open
```

Klikkaa tekstiä **"Send Request"** joka ilmestyy jokaisen pyynnön yläpuolelle.

Vastaus avautuu uuteen välilehteen VS Codessa.

### 8.3 Kokeile erilaisia hakuja

Muokkaa pyyntöjä suoraan tiedostossa ja klikkaa "Send Request":
```http
### Hae IT-yrityksiä
GET {{api}}/companies?q=IT&city=Helsinki

### Pian sulkeutuvat (14 päivää)
GET {{api}}/procurement/closing-soon?days=14
```

---

## VAIHE 9: Claude Code -integraatio

Claude Code on AI-kehitystyökalu joka ymmärtää koko projektin ja osaa muokata koodia.

### 9.1 Asenna Claude Code

**Missä:** Terminaalissa (missä tahansa)

```bash
npm install -g @anthropic-ai/claude-code
```

Tarkista:
```bash
claude --version
```

### 9.2 Kirjaudu sisään

```bash
claude
```

Ensimmäisellä kerralla Claude Code pyytää kirjautumaan:
- Valitse kirjautumistapa (Anthropic Console tai muut vaihtoehdot)
- Seuraa ohjeita selaimessa
- Palaa terminaaliin

### 9.3 Käynnistä projektissa

**Missä:** Terminaalissa, projektin juurikansiossa (`datacrm`)

```bash
cd ~/Projects/datacrm   # navigoi projektiin
claude                   # käynnistä Claude Code
```

Claude Code lukee automaattisesti `CLAUDE.md`-tiedoston ja ymmärtää:
- Projektin rakenteen ja tarkoituksen
- Teknologiavalinnat
- Konventiot (rahayksiköt sentteinä, Y-tunnusmuoto jne.)
- Kaikki tiedostot

### 9.4 Esimerkkejä Claude Coden käytöstä

Kirjoita Claude Code -sessiossa:

```
Lisää endpoint joka palauttaa yrityksen kilpailijat saman toimialan perusteella
```

```
Tee YTJ API -integraatio: hae yrityksen tiedot avoindata.prh.fi:stä Y-tunnuksella
```

```
Kirjoita pytest-testit companies-API:n haku-endpointille
```

```
Paranna matching-pisteytykseen maantieteellinen tekijä: lähellä olevat yritykset saavat lisäpisteitä
```

Claude Code osaa:
- Lukea ja muokata kaikkia projektin tiedostoja
- Luoda uusia tiedostoja
- Ajaa komentoja (testit, Docker, curl)
- Tehdä git-committeja pyydettäessä

---

## VAIHE 10: Päivittäinen työnkulku

### 10.1 Aloita työpäivä

```bash
# 1. Käynnistä Docker (jos ei ole päällä)
make up

# 2. Avaa VS Code
code .

# 3. Tarkista että kaikki toimii
make health
```

### 10.2 Tee muutoksia

Muokkaa koodia VS Codessa tai Claude Codella.

### 10.3 Testaa muutokset

```bash
# Tarkista API toimii
make health

# Katso logit
make logs

# Aja testit (kun niitä on)
make test
```

### 10.4 Tallenna muutokset Gitiin

```bash
# Katso mitä on muuttunut
git status
git diff

# Lisää muutokset
git add .

# Commit (kirjoita kuvaava viesti)
git commit -m "feat: lisätty aluesuodatus hankintahakuun"

# Pushaa GitHubiin
git push
```

### 10.5 Lopeta työpäivä

```bash
# Sammuta Docker-palvelut (valinnainen, säästää muistia)
make down
```

---

## VAIHE 11: Uuden ominaisuuden kehitys (branch-työnkulku)

### 11.1 Luo uusi branch

```bash
# Varmista olet main-branchissa
git checkout main
git pull

# Luo uusi branch
git checkout -b feature/ytj-integration
```

### 11.2 Kehitä ominaisuus

Muokkaa koodia VS Codessa tai Claude Codella.

### 11.3 Commit ja push

```bash
git add .
git commit -m "feat: YTJ API integration for company data"
git push -u origin feature/ytj-integration
```

### 11.4 Tee Pull Request

1. Avaa GitHub → repositoriosi sivu
2. GitHub näyttää keltaisen bannerin: "feature/ytj-integration had recent pushes"
3. Klikkaa **Compare & pull request**
4. Kirjoita kuvaus
5. Klikkaa **Create pull request**

### 11.5 Merge mainiin

1. Pull Requestissa: klikkaa **Merge pull request**
2. Klikkaa **Confirm merge**
3. Lokaalisti:
```bash
git checkout main
git pull
```

---

## Pikakomennot (cheat sheet)

### Docker
| Komento | Mitä tekee |
|---------|-----------|
| `make up` | Käynnistä kaikki palvelut |
| `make down` | Sammuta kaikki |
| `make build` | Rebuild + käynnistä |
| `make logs` | Näytä API-logit (live) |
| `make health` | Tarkista API-status |

### Tietokanta
| Komento | Mitä tekee |
|---------|-----------|
| `make seed` | Populoi testidataa |
| `make db-shell` | Avaa SQL-komentorivi |
| `make reset` | Tyhjennä DB ja luo uudelleen ⚠️ |

### AI
| Komento | Mitä tekee |
|---------|-----------|
| `make ai-setup` | Alusta segmentit + embeddings |
| `make ai-costs` | Näytä AI-kustannukset |

### Git
| Komento | Mitä tekee |
|---------|-----------|
| `git status` | Mitä on muuttunut? |
| `git add .` | Lisää kaikki muutokset |
| `git commit -m "viesti"` | Tallenna muutokset |
| `git push` | Lähetä GitHubiin |
| `git pull` | Hae uusimmat GitHubista |
| `git log --oneline -10` | Viimeiset 10 committia |
| `git checkout -b nimi` | Luo uusi branch |
| `git checkout main` | Vaihda main-branchiin |

### VS Code pikanäppäimet
| Näppäin | Mitä tekee |
|---------|-----------|
| `Ctrl+`` | Avaa/sulje terminaali |
| `Ctrl+Shift+P` | Komentovalikko |
| `F5` | Käynnistä debug |
| `Ctrl+Shift+G` | Git-paneeli |
| `Ctrl+Shift+X` | Extensions-paneeli |

---

## Ongelmanratkaisu

### "docker compose" ei toimi
→ Varmista Docker Desktop on käynnissä (tarkista taskbar-ikoni)

### "make" ei toimi (Windows)
→ Käytä suoraan docker compose -komentoja:
- `make up` → `docker compose up -d`
- `make seed` → `docker compose exec api python -m scripts.seed`
- `make logs` → `docker compose logs -f api`

### API ei vastaa (localhost:8000)
```bash
# Tarkista kontit
docker compose ps

# Tarkista logit
docker compose logs api
docker compose logs db
```

### Tietokantavirhe
```bash
# Resetoi kaikki (tuhoaa datan)
make reset
# Tai: docker compose down -v && docker compose up -d

# Odota 10s, sitten:
make seed
```

### Git push pyytää salasanaa
→ Käytä Personal Access Tokenia salasanan sijaan:
GitHub → Settings → Developer settings → Personal access tokens → Generate
