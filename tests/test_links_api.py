
"""
Integration tests for POST /api/links.

The api_context fixture provides:
1. A FastAPI TestClient
2. A temporary API key
3. A SQLAlchemy connection to snip_url_test

Test records are rolled back after each test.
"""

from sqlalchemy import text


# ---------------------------------------------------------
# TEST 1: Successful URL creation — HTTP 201
# ---------------------------------------------------------

def test_create_link_success(api_context):
    client, api_key, _ = api_context

    response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={
            "long_url": "https://www.python.org/"
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["long_url"] == "https://www.python.org/"
    assert len(data["code"]) == 7
    assert data["short_url"].endswith(data["code"])


# ---------------------------------------------------------
# TEST 2: Invalid API key — HTTP 401
# ---------------------------------------------------------

def test_create_link_invalid_api_key(api_context):
    client, _, _ = api_context

    response = client.post(
        "/api/links",
        headers={"X-API-Key": "invalid-api-key"},
        json={
            "long_url": "https://www.python.org/"
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


# ---------------------------------------------------------
# TEST 3: Duplicate custom alias — HTTP 409
# ---------------------------------------------------------

def test_create_link_duplicate_alias(api_context):
    client, api_key, _ = api_context

    headers = {"X-API-Key": api_key}

    first_response = client.post(
        "/api/links",
        headers=headers,
        json={
            "long_url": "https://www.python.org/",
            "custom_alias": "python123"
        },
    )

    assert first_response.status_code == 201
    assert first_response.json()["code"] == "python123"

    second_response = client.post(
        "/api/links",
        headers=headers,
        json={
            "long_url": "https://www.github.com/",
            "custom_alias": "python123"
        },
    )

    assert second_response.status_code == 409


# ---------------------------------------------------------
# TEST 4: Invalid URL — HTTP 422
# ---------------------------------------------------------

def test_create_link_invalid_url(api_context):
    client, api_key, _ = api_context

    response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={
            "long_url": "not-a-valid-url"
        },
    )

    assert response.status_code == 422

    data = response.json()

    assert "detail" in data
    assert len(data["detail"]) > 0


# ---------------------------------------------------------
# TEST 5: MySQL database persistence
# ---------------------------------------------------------

def test_create_link_database_persistence(api_context):
    client, api_key, connection = api_context

    response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={
            "long_url": "https://www.python.org/",
            "custom_alias": "persist123"
        },
    )

    assert response.status_code == 201

    # Query the same database transaction used by the API.
    saved_code = connection.execute(
        text(
            "SELECT code FROM links "
            "WHERE code = :code"
        ),
        {"code": "persist123"},
    ).scalar_one_or_none()

    assert saved_code == "persist123"
