from uuid6 import uuid7
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.models.base import Base


class Coupon(Base):
    __tablename__ = "coupons"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7,
    )

    # Unique code (enforced case-insensitively at table level so one code cannot be shared/duplicated)
    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # Classification: "influencer" | "generic"
    coupon_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="generic",
        index=True,
    )

    # Benefit calculation: "percentage" | "flat" | "bogo"
    discount_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="percentage",
    )

    # 15.00 for 15% or 250.00 for ₹250
    discount_value: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=0.0,
    )

    # Max savings cap for percentage discounts (e.g. 20% off up to ₹500)
    max_discount_cap: Mapped[float | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    # Minimum spend or item count requirements
    min_order_value: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=0.0,
    )

    min_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # Optional BOGO configuration e.g. {"buy_qty": 2, "free_qty": 1, "target_size": "50ml"}
    bogo_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Optional attribution to an influencer user (centralized users.id) + per-coupon commission
    influencer_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    commission_type: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,  # "flat" (₹/order) | "percentage" (% of subtotal)
    )

    commission_value: Mapped[float | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    # Redemptions limits
    total_usage_limit: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,  # None means unlimited
    )

    per_user_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    usage_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    start_date: Mapped[TIMESTAMP | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    expiry_date: Mapped[TIMESTAMP | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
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

    __table_args__ = (
        # Guarantee case-insensitive uniqueness so no two influencers can ever share the same coupon code
        Index("uq_coupons_code_lower", func.lower(code), unique=True),
        CheckConstraint("coupon_type IN ('generic', 'influencer')", name="ck_coupons_valid_type"),
        CheckConstraint(
            "(coupon_type <> 'generic') OR (influencer_id IS NULL)",
            name="ck_coupons_generic_no_influencer",
        ),
        CheckConstraint("per_user_limit >= 1", name="ck_coupons_positive_per_user_limit"),
        CheckConstraint(
            "(total_usage_limit IS NULL) OR (total_usage_limit >= per_user_limit)",
            name="ck_coupons_total_gte_per_user",
        ),
    )
