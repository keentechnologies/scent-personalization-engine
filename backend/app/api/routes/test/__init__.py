from app.api.routes.test.dispenser_test import router as dispenser_test_router
from app.api.routes.test.jwt_test import router as jwt_router
from app.api.routes.test.msg91_test import router as msg91_router
from app.api.routes.test.nimbus_test import router as nimbus_router
from app.api.routes.test.redis_test import router as redis_router

__all__ = [
    "dispenser_test_router",
    "jwt_router",
    "msg91_router",
    "nimbus_test_router",
    "redis_router",
]
