
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.exceptions import RedisError

from app.core.redis import (
    check_redis_connection,
    close_redis_connection,
)
from app.routers.auth import router as auth_router
from app.routers.links import (
    router as links_router,
    redirect_router,
)


# Configure application logging.
logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# FASTAPI APPLICATION LIFECYCLE
# ---------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage Redis connection during application lifecycle.
    """

    # STARTUP
    try:
        check_redis_connection()
        logger.info("Redis connection established successfully.")

    except (RedisError, OSError) as exc:
        logger.warning(
            "Redis is unavailable. Application will start "
            "without Redis: %s",
            exc,
        )

    # Application runs here.
    yield

    # SHUTDOWN
    try:
        close_redis_connection()
        logger.info("Redis connection pool closed successfully.")

    except (RedisError, OSError) as exc:
        logger.warning(
            "Error while closing Redis connection: %s",
            exc,
        )


# ---------------------------------------------------------
# CREATE FASTAPI APPLICATION
# ---------------------------------------------------------

app = FastAPI(
    title="Snip URL API",
    lifespan=lifespan,
)


# ---------------------------------------------------------
# REGISTER ROUTERS
# ---------------------------------------------------------

app.include_router(auth_router)
app.include_router(links_router)
app.include_router(redirect_router)


# ---------------------------------------------------------
# HOME ENDPOINT
# ---------------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Snip URL API",
        "status": "running",
    }
