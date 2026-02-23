# CLAUDE.md — DataCRM Project Context

## Mikä tämä on
Suomalainen yritystieto- ja julkisten hankintojen CRM-järjestelmä. Yhdistää Mercell-tyylisen hankintaseurannan ja Vainu-tyylisen yritystiedon yhdeksi työkaluksi.

## Teknologiat
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), asyncpg
- **Tietokanta:** PostgreSQL 16 + pgvector (vektorihaku)
- **AI:** Claude API (Sonnet), Voyage AI embeddings, 1024-dim vektorit
- **Infra:** Docker Compose, Makefile
- **Frontend:** React (tulossa, prototyyppi olemassa JSX:nä)

## Kielikäytäntö
- **Koodi, muuttujat, funktiot:** englanniksi (`get_company`, `procurement_notices`)
- **Kommentit ja docstringit:** suomeksi tai englanniksi (molemmat OK)
- **API-vastausten kenttänimet:** englanniksi (`business_id`, `buyer_type`)
- **UI-tekstit ja käyttäjälle näkyvä sisältö:** suomeksi
- **README ja dokumentaatio:** suomeksi (pääkieli)

## Rakenne
```
app/
├── main.py                 # FastAPI-sovellus, CORS, reititys
├── api/                    # API-endpointit (5 moduulia)
│   ├── companies.py        # /api/v1/companies
│   ├── procurement.py      # /api/v1/procurement
│   ├── buyers.py           # /api/v1/buyers
│   ├── analytics.py        # /api/v1/analytics
│   └── ai.py               # /api/v1/ai (haku, matchaus, tiivistelmät, luokittelu)
├── models/
│   ├── database.py         # SQLAlchemy ORM (20+ taulua)
│   └── schemas.py          # Pydantic request/response
├── services/
│   ├── ai_core.py          # Claude + Embedding clientit
│   ├── embeddings.py       # Vektorigeneraatio + semanttinen haku
│   ├── matching.py         # 4-signaalin matchaus (vektori+CPV+historia+koko)
│   ├── summarization.py    # Claude-tiivistelmät
│   └── classification.py   # 700+ toimialasegmenttiluokittelu
└── db/
    └── session.py          # Async DB session
```

## Datalähteet
Avoimet: YTJ/PRH API (yritysrekisteri), HILMA AVP (hankintailmoitukset), PRH XBRL (tilinpäätökset), Verohallinto (verotiedot), Traficom (verkkotunnukset), Tilastokeskus, Handata (ostolaskut), TED eForms (EU-hankinnat).

## Komennot
```bash
make setup          # Ensimmäinen asennus (Docker + seed)
make up             # Käynnistä
make down           # Sammuta
make seed           # Populoi testidata
make reset          # Nollaa kanta
make embeddings     # Generoi AI-embeddings
make segments       # Alusta toimialasegmentit
make test           # Testit
make lint           # Ruff-tarkistus
```

## Tärkeää muistaa
- Kaikki rahamäärät tallennetaan **sentteinä** (BigInteger), ei euroina
- Y-tunnus on muotoa `1234567-8` (7 numeroa + tarkistusmerkki)
- CPV-koodit ovat EU-standardin mukaisia hankintanumikkeita (esim. 72000000 = IT)
- Hankintailmoitusten statusket: PLANNED → OPEN → CLOSING → CLOSED → EVALUATION → AWARDED
- pgvector käyttää HNSW-indeksiä ja kosinisamankaltaisuutta (operator: `<=>`)
- AI-matchaus pisteyttää: vektori 40% + CPV 25% + historia 20% + koko 15%
- Kaikki AI-kutsut logitetaan `ai_task_log`-tauluun kustannusseurantaa varten
