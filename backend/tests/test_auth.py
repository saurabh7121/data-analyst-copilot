import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.auth import UserPublic
from app.services.auth_service import (
    AuthException,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.services.llm.prompt_builder import prompt_builder

client = TestClient(app)


def test_password_hash_and_verify():
    pw = "SuperSecret123!"
    hashed = hash_password(pw)
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password(pw, None) is False


def test_jwt_create_and_decode():
    user = UserPublic(user_id=42, email="analyst@example.com", full_name="Test Analyst", auth_provider="local")
    token = create_access_token(user)
    decoded = decode_access_token(token)
    assert decoded.user_id == 42
    assert decoded.email == "analyst@example.com"
    assert decoded.full_name == "Test Analyst"


def test_jwt_rejects_tampered_token():
    with pytest.raises(AuthException):
        decode_access_token("invalid.jwt.token")


def test_protected_routes_require_auth():
    res_ask = client.post("/api/query/ask", json={"question": "Show top 5 products"})
    assert res_ask.status_code == 401

    res_schema = client.get("/api/schema")
    assert res_schema.status_code == 401


def test_prompt_builder_includes_conversation_history():
    history = [
        {"question": "Show top 5 products", "sql": "SELECT product_name FROM products LIMIT 5"}
    ]
    prompt = prompt_builder.build_system_prompt("TABLE: products", history=history)
    assert "CONVERSATION HISTORY" in prompt
    assert "Show top 5 products" in prompt
    assert "SELECT product_name FROM products LIMIT 5" in prompt
