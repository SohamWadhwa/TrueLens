"""SQLAlchemy database models."""

from datetime import datetime
from sqlalchemy import Column, String, Text, Float, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncAttrs

from .schemas import Verdict, VerificationStatus, EvidenceStance


class Base(AsyncAttrs, DeclarativeBase):
    """Base class for SQLAlchemy models."""
    pass


class Verification(Base):
    """Verification request record."""
    __tablename__ = "verifications"

    id = Column(String(36), primary_key=True)
    input_text = Column(Text, nullable=False)
    input_url = Column(String(2048), nullable=True)
    status = Column(SQLEnum(VerificationStatus), default=VerificationStatus.PENDING)
    overall_verdict = Column(SQLEnum(Verdict), nullable=True)
    overall_confidence = Column(Float, nullable=True)
    summary = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    claims = relationship("Claim", back_populates="verification", cascade="all, delete-orphan")


class Claim(Base):
    """Extracted claim record."""
    __tablename__ = "claims"

    id = Column(String(36), primary_key=True)
    verification_id = Column(String(36), ForeignKey("verifications.id"), nullable=False)
    text = Column(Text, nullable=False)
    original_context = Column(Text, nullable=False)
    claim_type = Column(String(50), default="general")
    verdict = Column(SQLEnum(Verdict), nullable=True)
    confidence_score = Column(Float, nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    verification = relationship("Verification", back_populates="claims")
    evidence_items = relationship("Evidence", back_populates="claim", cascade="all, delete-orphan")


class Evidence(Base):
    """Evidence record for a claim."""
    __tablename__ = "evidence"

    id = Column(String(36), primary_key=True)
    claim_id = Column(String(36), ForeignKey("claims.id"), nullable=False)
    url = Column(String(2048), nullable=False)
    title = Column(String(500), nullable=False)
    content_summary = Column(Text, nullable=False)
    stance = Column(SQLEnum(EvidenceStance), nullable=False)
    credibility_score = Column(Float, nullable=False)
    source_type = Column(String(50), default="unknown")
    raw_content = Column(Text, nullable=True)  # Store raw scraped content
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    claim = relationship("Claim", back_populates="evidence_items")


class FactCheck(Base):
    """Cached fact-check result."""
    __tablename__ = "fact_checks"

    id = Column(String(36), primary_key=True)
    claim_id = Column(String(36), ForeignKey("claims.id"), nullable=False)
    claim_reviewed = Column(Text, nullable=False)
    rating = Column(String(100), nullable=False)
    publisher = Column(String(200), nullable=False)
    url = Column(String(2048), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
