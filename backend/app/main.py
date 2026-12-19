
from fastapi import FastAPI, HTTPException

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import engine

from app.routers.monitoring import router as monitoring_router
from app.routers.posture import router as posture_router
from app.routers.warning import router as warning_router
from app.routers.result import router as result_router
from app.routers.history import router as history_router
from app.routers.classification import router as classification_router
from app.routers.ai_recommendation import router as ai_recommendation_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "REST API Sistem Monitoring dan Klasifikasi "
        "Postur Duduk Menggunakan Pose Estimation Berbasis Web"
    ),
)


app.include_router(monitoring_router)
app.include_router(posture_router)
app.include_router(warning_router)
app.include_router(result_router)
app.include_router(history_router)
app.include_router(classification_router)
app.include_router(ai_recommendation_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to PostureCare API",
        "version": settings.APP_VERSION,
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }


@app.get("/health/db")
def database_health_check():
    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

        return {
            "status": "ok",
            "database": database_name,
            "connection": "connected",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
