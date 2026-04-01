"""API dependencies for routes."""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Annotated
from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.database import get_session
from app.db.repository import VerificationRepository


# Simple in-memory rate limiter (replace with Redis for production)
_rate_limit_store: dict[str, list[datetime]] = defaultdict(list)


async def get_repository(
    session: Annotated[AsyncSession, Depends(get_session)]
) -> VerificationRepository:
    """Get repository instance."""
    return VerificationRepository(session)


async def rate_limit(request: Request):
    """Rate limit middleware - limits requests per day per IP."""
    settings = get_settings()

    # Get client IP
    client_ip = request.client.host if request.client else "unknown"

    # Clean old entries
    now = datetime.utcnow()
    cutoff = now - timedelta(days=1)
    _rate_limit_store[client_ip] = [
        ts for ts in _rate_limit_store[client_ip] if ts > cutoff
    ]

    # Check limit
    if len(_rate_limit_store[client_ip]) >= settings.rate_limit_per_day:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Maximum {settings.rate_limit_per_day} verifications per day.",
        )

    # Record this request
    _rate_limit_store[client_ip].append(now)
