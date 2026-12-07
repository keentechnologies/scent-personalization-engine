from uuid6 import uuid7
from sqlalchemy import ForeignKey, Integer, String, Text, Boolean
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base


class OpsMasterStage(Base):
    __tablename__ = "ops_master_stages"

    stage_code: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=False
    )

    stage_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    action_button_label: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )


class OpsWorkOrder(Base):
    __tablename__ = "ops_work_orders"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7
    )

    work_order_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True
    )

    source_order_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id"),
        unique=True,
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="in_production",
        nullable=False,
        index=True
    )

    priority: Mapped[int] = mapped_column(
        Integer,
        default=100,
        nullable=False
    )

    total_units_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    completed_units_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    created_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    items: Mapped[list["OpsWorkOrderItem"]] = relationship(
        "OpsWorkOrderItem",
        back_populates="work_order",
        cascade="all, delete-orphan"
    )


class OpsWorkOrderItem(Base):
    __tablename__ = "ops_work_order_items"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7
    )

    work_order_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_work_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    source_order_item_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("order_items.id"),
        nullable=False,
        index=True
    )

    oid: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    unit_index: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    current_stage_code: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ops_master_stages.stage_code"),
        default=1,
        nullable=False,
        index=True
    )

    is_held: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    hold_reason: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    work_order: Mapped["OpsWorkOrder"] = relationship(
        "OpsWorkOrder",
        back_populates="items"
    )


class OpsStageTraceLog(Base):
    __tablename__ = "ops_stage_trace_logs"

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
        nullable=True,
        index=True
    )

    from_stage_code: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    to_stage_code: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    stage_status: Mapped[str] = mapped_column(
        String(30),
        default="COMPLETED",
        nullable=False
    )

    unit_validation_passed: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    queue_validation_passed: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    start_time: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    end_time: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )

    performed_by_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ops_user_credentials.id"),
        nullable=True
    )

    override_reason: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )
