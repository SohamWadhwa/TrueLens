"""Health check routes."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "service": "fakenews-detector"}


@router.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Fake News Detection API",
        "version": "0.1.0",
        "description": "Multi-agent fake news verification system",
        "docs": "/docs",
    }
