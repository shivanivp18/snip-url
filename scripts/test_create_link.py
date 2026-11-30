
import getpass

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.db import SessionLocal
from app.main import app
from app.models import Link


api_key = getpass.getpass("Enter your API key: ")

with SessionLocal() as db:
    before = db.scalar(select(func.count()).select_from(Link))

with TestClient(app) as client:
    response = client.post(
        "/api/links",
        headers={"X-API-Key": api_key},
        json={"long_url": "https://www.python.org/"},
    )

print("HTTP status:", response.status_code)
print("Response:", response.text)

with SessionLocal() as db:
    after = db.scalar(select(func.count()).select_from(Link))

print("Links before:", before)
print("Links after:", after)
