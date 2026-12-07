from uuid6 import uuid7
from sqlalchemy import ForeignKey, Integer, String, Numeric, Text, Boolean
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base


class OpsDispenserJob(Base):
    __tablename__ = "ops_dispenser_jobs"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7
    )

    work_order_item_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_work_order_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    oid: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    device_id: Mapped[str] = mapped_column(
        String(50),
        default="esp32_accord_01",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="QUEUED",  # QUEUED, EXECUTING, COMPLETED, ABORTED, FAILED
        nullable=False,
        index=True
    )

    total_dispense_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=0.00,
        nullable=False
    )

    error_message: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    started_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )

    operator_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_user_credentials.id", ondelete="SET NULL"),
        nullable=True
    )

    operator_username: Mapped[str] = mapped_column(
        String(50),
        nullable=True
    )

    operator_full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )

    steps: Mapped[list["OpsDispenserJobStep"]] = relationship(
        "OpsDispenserJobStep",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="OpsDispenserJobStep.step_index"
    )


class OpsDispenserJobStep(Base):
    __tablename__ = "ops_dispenser_job_steps"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7
    )

    job_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_dispenser_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    step_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    action_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False  # HOME_ALL, ROTATE_CAROUSEL, DISPENSE_SINGLE_SLOT, EMERGENCY_STOP
    )

    slot_number: Mapped[int] = mapped_column(
        Integer,
        nullable=True
    )

    accord_id: Mapped[str] = mapped_column(
        String(50),
        nullable=True
    )

    accord_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )

    requested_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=0.00,
        nullable=False
    )

    calculated_offset_mm: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=12.00,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="PENDING",  # PENDING, SENT, ACKNOWLEDGED, EXECUTING, SUCCESS, FAILED, ABORTED
        nullable=False
    )

    error_message: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    started_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )

    completed_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )

    command_id: Mapped[str] = mapped_column(
        String(50),
        nullable=True
    )

    pre_dispense_volume_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    post_dispense_volume_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    dispensed_ml: Mapped[float] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    duration_seconds: Mapped[float] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    job: Mapped["OpsDispenserJob"] = relationship(
        "OpsDispenserJob",
        back_populates="steps"
    )
