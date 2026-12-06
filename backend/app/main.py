
"""
GuardianAI - Main Application.

Personal Digital Identity Protection System.
"""

import logging

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from starlette.concurrency import run_in_threadpool

from .database import initialize_database

from .assets import router as assets_router

from .detection import router as detection_router

from .ai_routes import router as ai_router

from .ai_database import (
    initialize_ai_database,
    get_ai_database_statistics
)

from .ai_client import ai_client


BASE_DIR = Path(__file__).resolve().parents[2]

FRONTEND_DIR = BASE_DIR / "frontend"

logger = logging.getLogger(__name__)


# =========================================
# APPLICATION LIFECYCLE
# =========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    initialize_ai_database()

    print("GuardianAI database initialized.")

    print("GuardianAI frontend ready.")

    print("GuardianAI AI infrastructure ready.")

    print("GuardianAI neural search ready.")

    try:

        yield

    finally:

        await run_in_threadpool(
            ai_client.stop
        )

        print("GuardianAI AI worker stopped.")

        print("GuardianAI shutting down.")


# =========================================
# APPLICATION CONFIGURATION
# =========================================

app = FastAPI(

    title="GuardianAI",

    description=(
        "Personal Digital Identity Protection "
        "and Neural Image Detection System"
    ),

    version="0.3.0",

    lifespan=lifespan

)


# =========================================
# API ROUTERS
# =========================================

app.include_router(assets_router)

app.include_router(detection_router)

app.include_router(ai_router)


# =========================================
# FRONTEND FILES
# =========================================

app.mount(

    "/static",

    StaticFiles(
        directory=str(FRONTEND_DIR)
    ),

    name="static"

)


# =========================================
# DASHBOARD
# =========================================

@app.get("/", include_in_schema=False)
def home():

    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


# =========================================
# APPLICATION INFORMATION
# =========================================

@app.get("/api/info", tags=["System"])
def application_info():

    return {

        "application": "GuardianAI",

        "status": "running",

        "version": "0.3.0",

        "architecture": "local-first",

        "ai_engine": "SSCD",

        "database": "SQLite",

        "vector_search": "NumPy"

    }


# =========================================
# BACKEND HEALTH
# =========================================

@app.get("/health", tags=["System"])
def health():

    return {

        "application": "GuardianAI",

        "status": "healthy"

    }


# =========================================
# AI HEALTH
# =========================================

@app.get(
    "/api/ai/health",
    tags=["Artificial Intelligence"]
)
def ai_health():

    try:

        response = ai_client.health()

        return {

            "application": "GuardianAI",

            "status": "healthy",

            "worker_status":
                response["status"],

            "model_info":
                response["model_info"]

        }

    except Exception as error:

        logger.exception(
            "AI worker health check failed."
        )

        raise HTTPException(

            status_code=503,

            detail="AI worker unavailable."

        ) from error


# =========================================
# AI DATABASE STATISTICS
# =========================================

@app.get(
    "/api/ai/statistics",
    tags=["Artificial Intelligence"]
)
def ai_statistics():

    try:

        return {

            "status": "success",

            **get_ai_database_statistics()

        }

    except Exception as error:

        logger.exception(
            "AI database statistics failed."
        )

        raise HTTPException(

            status_code=500,

            detail=(
                "Unable to retrieve AI statistics."
            )

        ) from error
from .evidence import router as evidence_router
app.include_router(evidence_router)

from .watermark import router as watermark_router
app.include_router(watermark_router)

from .video_routes import router as video_router
app.include_router(video_router)
# =========================================
# GuardianAI Security Middleware
# =========================================

from .security import GuardianSecurityMiddleware

app.add_middleware(GuardianSecurityMiddleware)