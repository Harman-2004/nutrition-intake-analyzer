from datetime import datetime, timedelta, timezone
from typing import Any, Union
import jwt
import bcrypt
import hashlib
from app.core.config import settings


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if the plain password matches the stored bcrypt hash."""
    # 1. Try standard direct bcrypt check (backward compatible with existing standard hashes)
    try:
        pwd_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        if bcrypt.checkpw(pwd_bytes, hashed_bytes):
            return True
    except Exception:
        pass

    # 2. Try SHA-256 pre-hashed verification (supports new and long passwords)
    try:
        sha256_hash = hashlib.sha256(plain_password.encode('utf-8')).hexdigest()
        if bcrypt.checkpw(sha256_hash.encode('utf-8'), hashed_password.encode('utf-8')):
            return True
    except Exception:
        pass

    return False


def get_password_hash(password: str) -> str:
    """Generate a bcrypt hash of the plain password pre-hashed with SHA-256."""
    sha256_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(sha256_hash.encode('utf-8'), salt)
    return hashed.decode('utf-8')



def create_access_token(
    subject: Union[str, Any], expires_delta: Union[timedelta, None] = None
) -> str:
    """Generate a JWT access token for authentication."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET_KEY, 
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt
