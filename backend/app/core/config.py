import os
from dotenv import load_dotenv

load_dotenv()


def _get_int(key: str, default: int) -> int:
    val = os.getenv(key)
    if val is not None and val.strip().isdigit():
        return int(val.strip())
    return default


def _get_bool(key: str, default: bool) -> bool:
    val = os.getenv(key)
    if val is not None and val.strip():
        return val.strip().lower() in ("true", "1", "yes")
    return default


class Settings:
    _raw_db_url = os.getenv("DATABASE_URL")
    if _raw_db_url:
        if _raw_db_url.startswith("postgresql://"):
            _raw_db_url = _raw_db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        elif _raw_db_url.startswith("postgresql+psycopg://"):
            _raw_db_url = _raw_db_url.replace("postgresql+psycopg://", "postgresql+psycopg2://", 1)

    DATABASE_URL = _raw_db_url
    DB_POOL_SIZE = _get_int("DB_POOL_SIZE", 10)
    DB_MAX_OVERFLOW = _get_int("DB_MAX_OVERFLOW", 20)
    DB_POOL_RECYCLE = _get_int("DB_POOL_RECYCLE", 1800)

    AUTO_MIGRATE = _get_bool("AUTO_MIGRATE", True)
    AUTO_SEED = _get_bool("AUTO_SEED", True)

    REDIS_URL = os.getenv("REDIS_URL")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES = _get_int(
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
        _get_int("JWT_ACCESS_TOKEN_EXPIRE_HOURS", _get_int("JWT_ACCESS_TOKEN_EXPIRE_DAYS", 7) * 24) * 60,
    )

    MSG91_AUTH_KEY = os.getenv("MSG91_AUTH_KEY")
    MSG91_VERIFY_URL = os.getenv(
        "MSG91_VERIFY_URL",
        "https://control.msg91.com/api/v5/widget/verifyAccessToken",
    )

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
    RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
    RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
    NIMBUS_ORIGIN_PINCODE = (os.getenv("NIMBUS_ORIGIN_PINCODE") or "560001").strip()

    ENVIRONMENT = (os.getenv("ENVIRONMENT") or "development").strip().lower()
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "*").split(",")
        if origin.strip()
    ]


def validate_settings() -> None:
    """Fail fast on startup if required configuration or production secrets are invalid."""
    missing = []
    if not settings.DATABASE_URL:
        missing.append("DATABASE_URL")
    if not settings.JWT_SECRET_KEY:
        missing.append("JWT_SECRET_KEY")
    if not settings.JWT_ALGORITHM:
        missing.append("JWT_ALGORITHM")

    if missing:
        raise RuntimeError(
            f"Missing required environment variable(s): {', '.join(missing)}"
        )

    if settings.ENVIRONMENT in ("staging", "production"):
        if settings.JWT_SECRET_KEY == "super_secret_key_change_later" or len(settings.JWT_SECRET_KEY) < 32:
            raise RuntimeError(
                "JWT_SECRET_KEY must be a strong random secret (>= 32 chars) in staging/production."
            )
        if not settings.CORS_ORIGINS or "*" in settings.CORS_ORIGINS:
            raise RuntimeError(
                "CORS_ORIGINS must list explicit frontend origins (not '*') in staging/production."
            )
        if not (settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET):
            raise RuntimeError(
                "RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are required in staging/production."
            )


settings = Settings()
