from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from src.infrastructure.api.fastapi.routes.production_batches import (
    router as production_batches_router,
    analytics_router as analytics_router,
)


app = FastAPI(
    title="Produktionscharge API",
    description="DDD Microservice for Production Batch Management",
    version="1.0.0",
)

# Include routes
app.include_router(production_batches_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")

# Mount static files for UI
app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
