from uuid6 import uuid7
from sqlalchemy import ForeignKey, Text, String
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base
from sqlalchemy.sql import func

class FinalUserRecommendation(Base):
    __tablename__ = "final_user_recommendation"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7,
    )

    session_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_sessions.id"),
        nullable=False,
        unique=True,
    )

    user_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
    )

    pipeline_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="v3_langgraph",
    )

    # Agent 5 final structured recommendations
    recommendations: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Full 5-agent audit trail (target_user_md, emotional_intent_md, etc.)
    audit_trace: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    created_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
