
"""
Integration tests for URL redirection.
"""
from datetime import datetime, timedelta, timezone


from sqlalchemy import text 




def test_redirect_existing_short_url(api_context):
    # Get the test client and temporary API key.
    client, api_key, connection = api_context

    # Step 1: Create a short URL.
    create_response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={
            "long_url": "https://www.python.org/",
            "custom_alias": "redirect123",
        },
    )

    assert create_response.status_code == 201

    # Step 2: Verify the link exists in the test database.
    saved_code = connection.execute(
        text("SELECT code FROM links WHERE code = :code"),
        {"code": "redirect123"},
    ).scalar_one_or_none()

    assert saved_code == "redirect123"

    # Step 3: Request the shortened URL.
    redirect_response = client.get(
        "/redirect123",
        follow_redirects=False,
    )

    # Step 4: Verify HTTP 302 and redirect destination.
    assert redirect_response.status_code == 302
    assert (
        redirect_response.headers["location"]
        == "https://www.python.org/"
    )

# ---------------------------------------------------------
# TEST 2: Unknown short code — HTTP 404
# ---------------------------------------------------------

def test_redirect_unknown_short_url(api_context):
    # Get the FastAPI test client.
    client, _, _ = api_context

    # Request a short code that does not exist.
    response = client.get(
        "/unknown123",
        follow_redirects=False,
    )

    # Verify HTTP 404 Not Found.
    assert response.status_code == 404

    # Verify the expected error message.
    assert response.json()["detail"] == "Short URL not found"


# ---------------------------------------------------------
# TEST 3: Expired short URL — HTTP 410 Gone
# ---------------------------------------------------------

def test_redirect_expired_short_url(api_context):
    client, api_key, connection = api_context

    # Step 1: Create a valid short URL.
    response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={
            "long_url": "https://www.python.org/",
            "custom_alias": "expired123",
        },
    )

    assert response.status_code == 201

    # Step 2: Simulate the passage of time by
    # setting expiration to yesterday in MySQL.
    yesterday = (
        datetime.now(timezone.utc)
        - timedelta(days=1)
    ).replace(tzinfo=None)

    connection.execute(
        text(
            "UPDATE links "
            "SET expires_at = :expires_at "
            "WHERE code = :code"
        ),
        {
            "expires_at": yesterday,
            "code": "expired123",
        },
    )

    # Step 3: Request the expired short URL.
    redirect_response = client.get(
        "/expired123",
        follow_redirects=False,
    )

    # Step 4: Verify the correct response.
    assert redirect_response.status_code == 410
    assert redirect_response.json()["detail"] == (
        "Short URL has expired"
    )
