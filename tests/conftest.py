
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth.security import generate_api_key, hash_api_key
from app.core.db import DATABASE_URL, get_db
from app.main import app
from app.models import ApiClient


# ---------------------------------------------------------
# TEST DATABASE CONFIGURATION
# ---------------------------------------------------------

# Safety check: verify the original database configuration.
if DATABASE_URL.database != "snip_url":
    raise RuntimeError(
        "Unexpected development database configuration"
    )

# Use only the separate testing database.
TEST_DATABASE_URL = DATABASE_URL.set(
    database="snip_url_test"
)

if TEST_DATABASE_URL.database != "snip_url_test":
    raise RuntimeError("Unsafe test database configuration")

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)


# ---------------------------------------------------------
# PYTEST FIXTURE
# ---------------------------------------------------------

@pytest.fixture
def api_context():
    """
    Provides:
    1. FastAPI TestClient
    2. Temporary API key
    3. SQLAlchemy database connection

    All database changes are rolled back after each test.
    """

    # Open a connection to the test database.
    with test_engine.connect() as connection:

        # Begin an outer transaction for test isolation.
        transaction = connection.begin()

        # Create sessions that join the outer transaction
        # using savepoints.
        TestSession = sessionmaker(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            # Generate a temporary API key.
            api_key = generate_api_key()

            # Register a temporary API client.
            with TestSession() as db:
                test_client = ApiClient(
                    name="Pytest Client",
                    key_hash=hash_api_key(api_key),
                )

                db.add(test_client)
                db.commit()

            # Override FastAPI's normal database dependency.
            def override_get_db():
                with TestSession() as db:
                    yield db

            if get_db in app.dependency_overrides:
                raise RuntimeError(
                    "Database dependency is already overridden"
                )

            app.dependency_overrides[get_db] = override_get_db

            # Create the FastAPI test client.
            with TestClient(app) as client:
                yield client, api_key, connection

        finally:
            # Remove the testing dependency override.
            app.dependency_overrides.pop(get_db, None)

            # Undo all changes made during the test.
            if transaction.is_active:
                transaction.rollback()
