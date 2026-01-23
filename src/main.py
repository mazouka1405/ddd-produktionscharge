from fastapi import FastAPI
from src.infrastructure.api.fastapi.routes.production_batches import (
    router as production_batches_router,
)


app = FastAPI(
    title="Produktionscharge API",
    description="DDD Microservice for Production Batch Management",
    version="1.0.0",
)

# Include routes
app.include_router(production_batches_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
