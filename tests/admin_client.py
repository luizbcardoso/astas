"""A logged-in admin client for the admin API tests."""
import pytest
from fastapi.testclient import TestClient

from api.main import app

ORIGIN = {"Origin": "http://localhost:8080"}


@pytest.fixture
def admin(db):
    client = TestClient(app, base_url="https://testserver", headers=ORIGIN)
    client.post("/api/admin/setup", json={"code": "test-setup-code", "email": "admin@example.org",
                                          "password": "correct horse battery"})
    return client
