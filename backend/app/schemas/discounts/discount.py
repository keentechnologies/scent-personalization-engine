from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, model_validator


def _check_percentage_bounds(
    discount_type: str | None,
    discount_value: float | None,
    commission_type: str | None,
    commission_value: float | None,
) -> None:
    if discount_type == "percentage" and discount_value is not None and discount_value > 100.0:
        raise ValueError("Percentage discount value cannot exceed 100%.")
    if commission_type == "percentage" and commission_value is not None and commission_value > 100.0:
        raise ValueError("Percentage commission value cannot exceed 100%.")


def _check_usage_limits(
    total_usage_limit: int | None,
    per_user_limit: int | None,
) -> None:
    if (
        total_usage_limit is not None
        and per_user_limit is not None
        and total_usage_limit < per_user_limit
    ):
        raise ValueError("Total usage limit must be greater than or equal to the per-user limit.")


# ==========================================
# Storefront / Checkout Schemas
# ==========================================

class ApplyCouponItem(BaseModel):
    size: str | None = None
    price: float = Field(0.0, ge=0.0)
    qty: int = Field(..., ge=1)


class ApplyCouponRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=50, description="Coupon code entered or selected in cart")
    session_id: UUID | None = Field(None, description="Active user session ID")
    items: list[ApplyCouponItem] = Field(default_factory=list, description="Live cart items from cart UI")


class ApplyCouponResponse(BaseModel):
    valid: bool
    code: str
    reason: str
    is_subtle_warning: bool = False
    shortfall: float = 0.0
    description: str | None = None
    discount_type: str | None = None
    discount_value: float | None = None
    max_discount_cap: float | None = None
    discount_amount: float = 0.0
    subtotal: float = 0.0
    new_subtotal: float = 0.0
    message: str


class AvailableCouponResponse(BaseModel):
    code: str
    description: str | None = None
    discount_type: str
    discount_value: float
    max_discount_cap: float | None = None
    min_order_value: float = 0.0
    min_quantity: int = 0
    is_eligible: bool = True
    shortfall: float = 0.0
    condition_message: str | None = None
    message: str | None = None


# ==========================================
# Coupon Management Schemas (Ops)
# ==========================================

class CouponCreateRequest(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    description: str | None = None
    coupon_type: str = Field("generic", description="'generic' or 'influencer'")
    discount_type: str = Field("percentage", description="'percentage', 'flat', or 'bogo'")
    discount_value: float = Field(..., ge=0.0)
    max_discount_cap: float | None = Field(None, ge=0.0)
    min_order_value: float = Field(0.0, ge=0.0)
    min_quantity: int = Field(0, ge=0)
    bogo_config: dict | None = None
    influencer_id: UUID | None = None
    commission_type: str | None = Field(None, description="'flat' or 'percentage' (for influencer coupons)")
    commission_value: float | None = Field(None, ge=0.0)
    total_usage_limit: int | None = Field(None, ge=1)
    per_user_limit: int = Field(1, ge=1)
    start_date: datetime | None = None
    expiry_date: datetime | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_percentages(self):
        _check_percentage_bounds(
            self.discount_type, self.discount_value, self.commission_type, self.commission_value
        )
        _check_usage_limits(self.total_usage_limit, self.per_user_limit)
        return self


class CouponUpdateRequest(BaseModel):
    code: str | None = None
    description: str | None = None
    discount_type: str | None = None
    discount_value: float | None = Field(None, ge=0.0)
    max_discount_cap: float | None = Field(None, ge=0.0)
    min_order_value: float | None = Field(None, ge=0.0)
    min_quantity: int | None = Field(None, ge=0)
    bogo_config: dict | None = None
    influencer_id: UUID | None = None
    commission_type: str | None = None
    commission_value: float | None = Field(None, ge=0.0)
    total_usage_limit: int | None = Field(None, ge=1)
    per_user_limit: int | None = Field(None, ge=1)
    start_date: datetime | None = None
    expiry_date: datetime | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_percentages(self):
        _check_percentage_bounds(
            self.discount_type, self.discount_value, self.commission_type, self.commission_value
        )
        _check_usage_limits(self.total_usage_limit, self.per_user_limit)
        return self


class CouponResponse(BaseModel):
    id: UUID
    code: str
    description: str | None
    coupon_type: str
    discount_type: str
    discount_value: float
    max_discount_cap: float | None
    min_order_value: float
    min_quantity: int
    bogo_config: dict | None
    influencer_id: UUID | None
    influencer_name: str | None = None
    commission_type: str | None = None
    commission_value: float | None = None
    total_usage_limit: int | None
    per_user_limit: int
    usage_count: int
    start_date: datetime | None
    expiry_date: datetime | None
    is_active: bool
    is_deleted: bool = False
    created_at: datetime
    updated_at: datetime


# ==========================================
# Influencer & Commission Schemas (Ops)
# ==========================================

class InfluencerCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=10, max_length=15)
    email: str | None = None


class InfluencerUpdateRequest(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    is_active: bool | None = None
    is_deleted: bool | None = None


class InfluencerResponse(BaseModel):
    id: UUID
    name: str
    phone: str
    email: str | None
    is_verified: bool = False
    is_active: bool
    is_deleted: bool = False
    total_orders_driven: int
    total_revenue_driven: float
    total_commission_earned: float
    assigned_coupons: list[str] = []
    created_at: datetime
