from sqlalchemy import ForeignKey, Integer, String, Numeric, Boolean
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base


class OpsDispenserSlot(Base):
    __tablename__ = "ops_dispenser_slots"

    slot_number: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=False  # Physical slot index 0 to 24
    )

    accord_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("master_accord_table.key", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    accord_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )

    current_volume_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=50.00,
        nullable=False
    )

    max_capacity_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=50.00,
        nullable=False
    )



    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    last_refilled_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    updated_by_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_user_credentials.id"),
        nullable=True
    )
