from fastapi import APIRouter
from app.core.config import settings

# --- Core & Storefront Routes ---
from app.api.routes.health import router as health_router
from app.api.routes.auth import storefront_auth_router as auth_router
from app.api.routes.session import router as sessions_router
from app.api.routes.cart import router as cart_router
from app.api.routes.address import router as address_router
from app.api.routes.order import router as order_router
from app.api.routes.recommendation import router as recommendation_router
from app.api.routes.discounts import router as discounts_router
from app.api.routes.pincode import router as pincode_router
from app.api.routes.promotions import (
    promotions_auth_router,
    promotions_discounts_router,
)

# --- Quiz Pipeline Routes (Sensitivity -> Occasion) ---
from app.api.routes.quiz import quiz_router

# --- Operations (Ops) Routes ---
from app.api.routes.ops.auth import router as ops_auth_router
from app.api.routes.ops.users import router as ops_users_router
from app.api.routes.ops.production import router as ops_production_router
from app.api.routes.ops.dispenser_config import router as ops_dispenser_config_router
from app.api.routes.ops.dispenser_execution import router as ops_dispenser_execution_router
from app.api.routes.ops.ethanol_execution import router as ops_ethanol_execution_router

# --- Test & Development Routes ---
from app.api.routes.test import (
    dispenser_test_router,
    jwt_router,
    msg91_router,
    nimbus_router,
    redis_router,
)

api_router = APIRouter()

# Register Core & Storefront
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(sessions_router)
api_router.include_router(cart_router)
api_router.include_router(address_router)
api_router.include_router(order_router)
api_router.include_router(recommendation_router)
api_router.include_router(discounts_router)
api_router.include_router(pincode_router)

# Register Quiz Pipeline
api_router.include_router(quiz_router)

# Register Promotions & Operations (Ops)
api_router.include_router(promotions_auth_router)
api_router.include_router(promotions_discounts_router)
api_router.include_router(ops_auth_router)
api_router.include_router(ops_users_router)
api_router.include_router(ops_production_router)
api_router.include_router(ops_dispenser_config_router)
api_router.include_router(ops_dispenser_execution_router, prefix="/api/v1")
api_router.include_router(ops_ethanol_execution_router, prefix="/api/v1")

# Register Test Routes (Only in Non-Production environments)
if settings.ENVIRONMENT != "production":
    api_router.include_router(redis_router)
    api_router.include_router(jwt_router)
    api_router.include_router(msg91_router)
    api_router.include_router(nimbus_router)
    api_router.include_router(dispenser_test_router)
