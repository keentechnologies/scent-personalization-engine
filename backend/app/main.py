import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


from app.api.router import api_router
from app.core.config import settings, validate_settings
from app.database import bootstrap_database
from app.services.mqtt_service import mqtt_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast if critical env configuration is missing or unsafe
    validate_settings()
    # Run DB connection check, migrations and seeding on startup
    bootstrap_database()
    # Start MQTT background listener
    mqtt_service.start()
    yield
    # Stop MQTT background listener on shutdown
    mqtt_service.stop()


_is_production = settings.ENVIRONMENT == "production"

app = FastAPI(
    title="Scent Personalization Engine",
    lifespan=lifespan,
    docs_url=None if _is_production else "/docs",
    redoc_url=None if _is_production else "/redoc",
    openapi_url=None if _is_production else "/openapi.json",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all application routes
app.include_router(api_router)

# Mount static files
from pathlib import Path
STATIC_DIR = Path(__file__).resolve().parent / "static"
if STATIC_DIR.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(STATIC_DIR)),
        name="static",
    )
