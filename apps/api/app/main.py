from app.api.listings import router as listings_router
from fastapi import FastAPI

app = FastAPI(
    title="DealKing API",
    description="AI-powered resale opportunity platform",
    version="0.1.0"
)

app.include_router(listings_router)


@app.get("/")
async def root():
    return {
        "name": "DealKing API",
        "status": "online",
        "version": "0.1.0"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }
