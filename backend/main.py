
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from backend.decision_routes import router as decision_router
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine
from backend.recommendation_routes import router as recommendation_router
from backend.ingestion.upload_routes import router as ingestion_router
from backend.pipeline_routes import router as pipeline_router

app = FastAPI(
    title="Cloud Cost Optimizer API",
    description="API for cloud cost analysis and optimization recommendations.",
    version="1.0.0"
)
app.include_router(recommendation_router)
app.include_router(decision_router)
app.include_router(ingestion_router)
app.include_router(pipeline_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "Cloud Cost Optimizer API is running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Cloud Cost Optimizer"
    }


@app.get("/api/db-health")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "Neon PostgreSQL"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
