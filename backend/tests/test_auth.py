import pytest
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.models.user import User
from app.core import security

client = TestClient(app)

def test_password_verification():
    """
    Test password hashing and verification, including long passwords.
    """
    short_pw = "shortpassword123"
    long_pw = "a" * 100  # 100 bytes long, exceeds standard bcrypt limit of 72 bytes
    
    hashed_short = security.get_password_hash(short_pw)
    hashed_long = security.get_password_hash(long_pw)
    
    # Verify correctness
    assert security.verify_password(short_pw, hashed_short) is True
    assert security.verify_password("wrongpassword", hashed_short) is False
    
    assert security.verify_password(long_pw, hashed_long) is True
    assert security.verify_password("a" * 99, hashed_long) is False


def test_password_backward_compatibility():
    """
    Test that standard pre-existing bcrypt hashes can still be verified.
    """
    # Create standard bcrypt hash using plain bcrypt directly (without SHA-256 pre-hashing)
    import bcrypt
    plain_pwd = "legacy_pwd_123"
    salt = bcrypt.gensalt()
    legacy_hash = bcrypt.hashpw(plain_pwd.encode('utf-8'), salt).decode('utf-8')
    
    assert security.verify_password(plain_pwd, legacy_hash) is True
    assert security.verify_password("wrong_pwd", legacy_hash) is False


def test_user_registration_endpoint():
    """
    Test user registration POST /api/v1/auth/register endpoint.
    """
    mock_db = AsyncMock()
    async def mock_refresh(obj):
        obj.id = uuid.uuid4()
        obj.created_at = datetime.now(timezone.utc)
        obj.updated_at = datetime.now(timezone.utc)
    mock_db.refresh.side_effect = mock_refresh
    
    # Mock select query checking if user exists (should return None/empty)
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = None
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        payload = {
            "email": "newuser@example.com",
            "password": "strongpassword123",
            "full_name": "New User",
            "daily_calorie_target": 2000
        }
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert "id" in data
        
        # Verify db.add was called
        assert mock_db.add.called
        assert mock_db.commit.called
    finally:
        app.dependency_overrides.clear()


def test_user_login_endpoint():
    """
    Test user login POST /api/v1/auth/login endpoint.
    """
    mock_db = AsyncMock()
    
    # Mock database to return a pre-existing User object
    import uuid
    dummy_user = User(
        id=uuid.uuid4(),
        email="user@example.com",
        hashed_password=security.get_password_hash("mypassword123"),
        full_name="Existing User",
        daily_calorie_target=2200,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = dummy_user
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        # Correct credentials sent as form data
        payload = {
            "username": "user@example.com",
            "password": "mypassword123"
        }
        response = client.post("/api/v1/auth/login", data=payload)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        
        # Incorrect credentials sent as form data
        payload_wrong = {
            "username": "user@example.com",
            "password": "wrongpassword"
        }
        response_wrong = client.post("/api/v1/auth/login", data=payload_wrong)
        assert response_wrong.status_code == 400
        assert response_wrong.json()["detail"] == "Incorrect email or password"
    finally:
        app.dependency_overrides.clear()


def test_protected_route_access():
    """
    Test accessing a protected route (GET /api/v1/auth/me) with a valid Bearer token,
    and verifying unauthorized behavior when the token is missing or invalid.
    """
    mock_db = AsyncMock()
    
    import uuid
    dummy_user = User(
        id=uuid.uuid4(),
        email="user@example.com",
        hashed_password=security.get_password_hash("mypassword123"),
        full_name="Existing User",
        daily_calorie_target=2200,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = dummy_user
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        # Generate valid token
        token = security.create_access_token(dummy_user.id)
        
        # Access with correct token in headers
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "user@example.com"
        assert data["full_name"] == "Existing User"
        
        # Access with invalid token
        headers_invalid = {"Authorization": "Bearer invalid_token"}
        response_invalid = client.get("/api/v1/auth/me", headers=headers_invalid)
        assert response_invalid.status_code == 401
        
        # Access with missing token
        response_missing = client.get("/api/v1/auth/me")
        assert response_missing.status_code == 401
    finally:
        app.dependency_overrides.clear()

