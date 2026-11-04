# Standard library imports for timestamp and timezone manipulation, path resolution, and environment variables
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os

# Third-party authentication, framework, security, and schema validation libraries
import jwt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Local application database dependencies and ORM models
from app.dependencies import get_db
from app.models.user import User

# Locate repository root and initialize environment variable loading from .env
PROJECT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_DIR / ".env")

# Cryptographic token signing configurations
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Initialize FastAPI authentication sub-router
router = APIRouter(prefix="/auth", tags=["Authentication"])

# Recommended password verification instance (handles argon2 / bcrypt)
password_hash = PasswordHash.recommended()


class LoginRequest(BaseModel):
    """Payload schema for inbound authentication credentials."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Payload schema for issuing JWT access tokens to authenticated clients."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate user credentials, verify account state, issue signed JWT access token, and record login timestamp.
    """
    # Guard against misconfigured server environments missing the JWT signing key
    if not SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication is not configured",
        )

    # Query user account by username
    user = db.query(User).filter(
        User.username == credentials.username
    ).first()

    # Reject if user does not exist or password hash fails verification
    if user is None or not password_hash.verify(
        credentials.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Prevent deactivated accounts from authenticating
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    # Calculate token lifecycle window using UTC
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    # Construct and sign JWT payload with standard and custom claims
    token = jwt.encode(
        {
            "sub": user.employee_id,
            "uid": user.user_id,
            "iat": now,
            "exp": expires_at,
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    # Audit the successful authentication event
    user.last_login_at = datetime.now()
    db.commit()

    # Return access token with lifetime in seconds
    return TokenResponse(
        access_token=token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )