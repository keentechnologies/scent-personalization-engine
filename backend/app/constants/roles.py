import enum


class UserRole(str, enum.Enum):
    CUSTOMER = "customer"
    AFFILIATE = "affiliate"
    PROMO_ADMIN = "promo_admin"
    OPS_ADMIN = "ops_admin"
    ADMIN = "admin"


ROLE_DISPLAY_NAMES: dict[UserRole, str] = {
    UserRole.CUSTOMER: "Customer",
    UserRole.AFFILIATE: "Affiliate Partner",
    UserRole.PROMO_ADMIN: "Promotions Admin",
    UserRole.OPS_ADMIN: "Operations Admin",
    UserRole.ADMIN: "Super Admin",
}
