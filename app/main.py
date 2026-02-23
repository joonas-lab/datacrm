"""
DataCRM — FastAPI Application
Yritystieto & Julkiset Hankinnat API
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.session import init_db, close_db
from app.api.companies import router as companies_router
from app.api.procurement import router as procurement_router
from app.api.buyers import router as buyers_router
from app.api.analytics import router as analytics_router
from app.api.ai import router as ai_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="DataCRM API",
    description=(
        "Suomalainen yritystieto- ja julkisten hankintojen CRM-järjestelmä.\n\n"
        "**Datalähteet:** YTJ/PRH, HILMA AVP, PRH XBRL, Verohallinto, "
        "Traficom, Tilastokeskus, Handata, TED eForms"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — sallitaan React-frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(companies_router, prefix="/api/v1/companies", tags=["Yritykset"])
app.include_router(procurement_router, prefix="/api/v1/procurement", tags=["Hankintailmoitukset"])
app.include_router(buyers_router, prefix="/api/v1/buyers", tags=["Hankintayksiköt"])
app.include_router(analytics_router, prefix="/api/v1/analytics", tags=["Analytiikka"])
app.include_router(ai_router, prefix="/api/v1/ai", tags=["AI / GenAI"])


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "DataCRM API",
        "version": "1.0.0",
        "docs": "/docs",
        "sources": [
            "YTJ/PRH (avoindata.prh.fi)",
            "HILMA AVP Read API (hankintailmoitukset.fi)",
            "PRH XBRL (tilinpäätökset)",
            "Verohallinto (yhteisöverotiedot)",
            "Traficom (.fi-verkkotunnukset)",
            "TED eForms (EU-hankinnat)",
            "Handata.fi (ostolaskudata)",
        ],
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
