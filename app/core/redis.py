
import os

import redis
from dotenv import load_dotenv


# Load environment variables from .env
load_dotenv()

# Read Redis connection URL.
REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://127.0.0.1:6380/0",
)

# Create a reusable Redis connection pool.
redis_client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3,
    health_check_interval=30,
)


def get_redis():
    """
    Return the shared Redis client.
    """
    return redis_client


def check_redis_connection():
    """
    Check whether Redis is reachable.
    """
    return redis_client.ping()


def close_redis_connection():
    """
    Close Redis connection pool.
    """
    redis_client.close()
