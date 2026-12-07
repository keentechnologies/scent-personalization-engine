from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes.discounts import router as storefront_discounts_router
from app.api.routes.promotions import promotions_auth_router, promotions_discounts_router
from app.constants.roles import UserRole
from app.core.auth.jwt_security import create_access_token
from app.core.auth.ops_security import hash_password
from app.core.dependencies import get_db
from app.models.address import Address
from app.models.base import Base
from app.models.discounts import Coupon, CouponRedemption
from app.models.recommendation import FinalUserRecommendation
from app.models.order import Order
from app.models.pricing import PriceConfig
from app.models.session import UserSession
from app.models.user import Role, User, UserRoleMapping
from app.services.auth import assign_role, authenticate_user, ensure_roles_seeded
from app.services.discounts import (
    get_influencer_performance,
    list_available_generic_coupons,
    record_coupon_redemption,
    validate_coupon_application,
)
from app.services.order.order_service import _evaluate_discount_and_payable


def _setup_test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(
        engine,
        tables=[
            Role.__table__,
            User.__table__,
            UserRoleMapping.__table__,
            UserSession.__table__,
            Address.__table__,
            PriceConfig.__table__,
            FinalUserRecommendation.__table__,
            Order.__table__,
            Coupon.__table__,
            CouponRedemption.__table__,
        ],
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine, TestingSession


def run_unit_and_api_tests():
    print("--- STARTING COMPREHENSIVE DISCOUNT & COUPON TESTS ---")
    _, TestingSession = _setup_test_db()
    db = TestingSession()

    # Seed authoritative price configuration
    db.add_all([
        PriceConfig(size="50ml", price=799.0),
        PriceConfig(size="100ml", price=1299.0),
    ])
    db.commit()

    test_app = FastAPI()
    test_app.include_router(promotions_auth_router)
    test_app.include_router(promotions_discounts_router)
    test_app.include_router(storefront_discounts_router)

    def _override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    test_app.dependency_overrides[get_db] = _override_get_db
    client = TestClient(test_app)

    now = datetime.now(timezone.utc)

    # 1. Seed Roles, Centralized Users, & Verify Promotions Portal Auth + RBAC
    seeded_roles = ensure_roles_seeded(db)
    assert set(seeded_roles.keys()) == {"customer", "affiliate", "promo_admin", "ops_admin", "admin"}

    promo_admin = User(
        email="promo@test.local",
        name="Promo Admin",
        password_hash=hash_password("SecretPass123!"),
        is_verified=True,
        is_active=True,
    )
    ops_viewer = User(
        phone_number="+919000000001",
        name="Ops Viewer",
        password_hash=hash_password("OpsViewer123!"),
        is_verified=True,
        is_active=True,
    )
    customer_a = User(phone_number="+919876543210", name="Customer A", is_verified=True)
    customer_b = User(phone_number="+918888822222", name="Customer B", is_verified=True)
    disabled_customer = User(phone_number="+917777700000", name="Disabled", is_verified=True, is_active=False)
    db.add_all([promo_admin, ops_viewer, customer_a, customer_b, disabled_customer])
    db.flush()

    assign_role(db, promo_admin, UserRole.PROMO_ADMIN)
    assign_role(db, ops_viewer, UserRole.OPS_ADMIN)
    assign_role(db, customer_a, UserRole.CUSTOMER)
    assign_role(db, customer_b, UserRole.CUSTOMER)
    assign_role(db, disabled_customer, UserRole.CUSTOMER)
    db.commit()
    db.refresh(promo_admin)
    db.refresh(ops_viewer)
    db.refresh(customer_a)
    db.refresh(customer_b)

    # Check Promotions login via case-insensitive email and wrong password rejection
    bad_login = client.post(
        "/api/promotions/auth/login",
        json={"identifier": "promo@test.local", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    login_promo = client.post(
        "/api/promotions/auth/login",
        json={"identifier": "PROMO@test.local", "password": "SecretPass123!"},
    )
    assert login_promo.status_code == 200, login_promo.text
    promo_token = login_promo.json()["access_token"]
    assert login_promo.json()["user"]["roles"] == ["promo_admin"]
    ops_headers = {"Authorization": f"Bearer {promo_token}"}

    me_res = client.get("/api/promotions/auth/me", headers=ops_headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "promo@test.local"

    # Ops Admin logs in via phone number: read allowed, write blocked (403)
    login_ops_viewer = client.post(
        "/api/promotions/auth/login",
        json={"identifier": "+919000000001", "password": "OpsViewer123!"},
    )
    assert login_ops_viewer.status_code == 200, login_ops_viewer.text
    ops_viewer_headers = {"Authorization": f"Bearer {login_ops_viewer.json()['access_token']}"}
    assert client.get("/api/promotions/discounts/coupons", headers=ops_viewer_headers).status_code == 200
    assert client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_viewer_headers,
        json={"code": "VIEWERFAIL", "coupon_type": "generic", "discount_type": "flat", "discount_value": 50.0},
    ).status_code == 403

    customer_a_token = create_access_token({"sub": str(customer_a.id), "roles": customer_a.roles, "auth_method": "otp"})
    customer_a_headers = {"Authorization": f"Bearer {customer_a_token}"}
    # Customer OTP JWT must be blocked from Promotions Portal endpoints
    assert client.get("/api/promotions/auth/me", headers=customer_a_headers).status_code == 403
    assert client.get("/api/promotions/discounts/coupons", headers=customer_a_headers).status_code == 403

    # Disabled customer rejected on storefront OTP authentication
    try:
        authenticate_user(db, "+917777700000")
        assert False, "Expected PermissionError for inactive user"
    except PermissionError:
        pass
    print("PASS: Centralized roles, Promotions email/phone login, RBAC, and OTP isolation verified")

    session_a = UserSession(user_id=customer_a.id, current_stage="cart")
    address_a = Address(
        consignee_name="Customer A",
        phone_number="+919876543210",
        address_type="Home",
        address_line_1="Line 1",
        city="Mumbai",
        state="Maharashtra",
        pincode="400001",
    )
    db.add_all([session_a, address_a])
    db.commit()
    db.refresh(session_a)
    db.refresh(address_a)

    # 2. Ops Registers Influencer Only (no coupon fields here), then creates Influencer Coupon linked to them
    res_inf = client.post(
        "/api/promotions/discounts/influencers",
        headers=ops_headers,
        json={
            "name": "Ananya Sharma",
            "phone": "+919999911111",
            "email": "ananya@creator.in",
        },
    )
    assert res_inf.status_code == 201, res_inf.text
    inf_data = res_inf.json()
    assert inf_data["is_verified"] is False
    assert inf_data["assigned_coupons"] == []
    influencer_id = inf_data["id"]
    influencer_uuid = UUID(influencer_id)

    # Attempting to create an 'influencer' coupon without linking a registered influencer fails
    unlinked_inf_coupon = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "NOINF10",
            "coupon_type": "influencer",
            "discount_type": "flat",
            "discount_value": 100.0,
        },
    )
    assert unlinked_inf_coupon.status_code == 400

    # Create ANANYA10 linked to the registered influencer
    res_ananya10 = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "ANANYA10",
            "coupon_type": "influencer",
            "discount_type": "flat",
            "discount_value": 200.0,
            "influencer_id": influencer_id,
            "commission_type": "percentage",
            "commission_value": 10.0,
        },
    )
    assert res_ananya10.status_code == 201, res_ananya10.text
    assert res_ananya10.json()["influencer_id"] == influencer_id

    # Ops tries linking generic coupon to influencer -> must return HTTP 400
    bad_generic_res = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "BADGEN",
            "coupon_type": "generic",
            "discount_type": "flat",
            "discount_value": 100.0,
            "influencer_id": influencer_id,
        },
    )
    assert bad_generic_res.status_code == 400

    # Ops tries creating duplicate coupon with different casing -> must return HTTP 400
    dup_res = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "ananya10",
            "coupon_type": "influencer",
            "discount_type": "flat",
            "discount_value": 50.0,
            "influencer_id": influencer_id,
            "commission_type": "flat",
            "commission_value": 50.0,
        },
    )
    assert dup_res.status_code == 400

    # Ops tries creating or updating >100% discount or >100% commission -> rejected
    bad_pct_create = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={"code": "PCT120", "coupon_type": "generic", "discount_type": "percentage", "discount_value": 120.0},
    )
    assert bad_pct_create.status_code in (400, 422)

    bad_comm_create = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "COMM105",
            "coupon_type": "influencer",
            "discount_type": "flat",
            "discount_value": 100.0,
            "influencer_id": influencer_id,
            "commission_type": "percentage",
            "commission_value": 105.0,
        },
    )
    assert bad_comm_create.status_code in (400, 422)

    ok_pct_coupon = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={"code": "MAX100PCT", "coupon_type": "generic", "discount_type": "percentage", "discount_value": 100.0},
    )
    assert ok_pct_coupon.status_code == 201
    max_id = ok_pct_coupon.json()["id"]

    # Partial update changing ONLY discount_value=150 on percentage coupon -> HTTP 400
    bad_partial_pct = client.put(
        f"/api/promotions/discounts/coupons/{max_id}",
        headers=ops_headers,
        json={"discount_value": 150.0},
    )
    assert bad_partial_pct.status_code == 400

    # Flat coupon (>100 ₹) switching discount_type to 'percentage' without lowering value -> HTTP 400
    flat_300 = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={"code": "FLAT300TEST", "coupon_type": "generic", "discount_type": "flat", "discount_value": 300.0},
    )
    assert flat_300.status_code == 201
    bad_type_switch = client.put(
        f"/api/promotions/discounts/coupons/{flat_300.json()['id']}",
        headers=ops_headers,
        json={"discount_type": "percentage"},
    )
    assert bad_type_switch.status_code == 400

    # Usage limit safety: total_usage_limit < per_user_limit rejected on create and partial updates
    bad_limits_create = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "BADLIMIT1",
            "coupon_type": "generic",
            "discount_type": "flat",
            "discount_value": 50.0,
            "total_usage_limit": 2,
            "per_user_limit": 5,
        },
    )
    assert bad_limits_create.status_code in (400, 422)

    ok_limits = client.post(
        "/api/promotions/discounts/coupons",
        headers=ops_headers,
        json={
            "code": "LIMIT2X5",
            "coupon_type": "generic",
            "discount_type": "flat",
            "discount_value": 50.0,
            "total_usage_limit": 5,
            "per_user_limit": 2,
        },
    )
    assert ok_limits.status_code == 201
    lim_id = ok_limits.json()["id"]
    assert ok_limits.json()["per_user_limit"] == 2
    assert ok_limits.json()["total_usage_limit"] == 5

    # Partial update lowering total_usage_limit below existing per_user_limit (2) -> HTTP 400
    assert client.put(f"/api/promotions/discounts/coupons/{lim_id}", headers=ops_headers, json={"total_usage_limit": 1}).status_code == 400
    # Partial update raising per_user_limit above existing total_usage_limit (5) -> HTTP 400
    assert client.put(f"/api/promotions/discounts/coupons/{lim_id}", headers=ops_headers, json={"per_user_limit": 6}).status_code == 400
    # Clearing total_usage_limit back to unlimited (null) succeeds
    cleared_lim = client.put(
        f"/api/promotions/discounts/coupons/{lim_id}",
        headers=ops_headers,
        json={"total_usage_limit": None, "per_user_limit": 3},
    )
    assert cleared_lim.status_code == 200
    assert cleared_lim.json()["total_usage_limit"] is None
    assert cleared_lim.json()["per_user_limit"] == 3

    assert client.delete(f"/api/promotions/discounts/coupons/{max_id}", headers=ops_headers).status_code == 200
    assert client.delete(f"/api/promotions/discounts/coupons/{flat_300.json()['id']}", headers=ops_headers).status_code == 200
    assert client.delete(f"/api/promotions/discounts/coupons/{lim_id}", headers=ops_headers).status_code == 200
    print("PASS: Ops registration creates unverified User & rejects invalid/duplicate/>100%/limit coupon rules")

    # 3. Create Generic Coupons & Influencer Condition Coupons for Edge-Case Testing
    c_generic_active = Coupon(
        code="SAVE20",
        description="20% off orders above ₹1000 (up to ₹300)",
        coupon_type="generic",
        discount_type="percentage",
        discount_value=20.0,
        max_discount_cap=300.0,
        min_order_value=1000.0,
        min_quantity=1,
        per_user_limit=1,
        is_active=True,
    )
    c_generic_minqty = Coupon(
        code="BUNDLE2",
        description="Flat ₹250 off on 2+ bottles",
        coupon_type="generic",
        discount_type="flat",
        discount_value=250.0,
        min_order_value=0.0,
        min_quantity=2,
        per_user_limit=2,
        is_active=True,
    )
    c_generic_bogo = Coupon(
        code="BOGO3",
        description="Buy 2 get 1 free",
        coupon_type="generic",
        discount_type="bogo",
        discount_value=0.0,
        bogo_config={"buy_qty": 2, "free_qty": 1},
        min_order_value=0.0,
        min_quantity=0,
        per_user_limit=1,
        is_active=True,
    )
    c_generic_paused = Coupon(
        code="PAUSED10",
        description="Currently paused offer",
        coupon_type="generic",
        discount_type="flat",
        discount_value=100.0,
        is_active=False,
    )
    c_generic_archived = Coupon(
        code="ARCHIVED10",
        description="Archived offer",
        coupon_type="generic",
        discount_type="flat",
        discount_value=100.0,
        is_active=False,
        is_deleted=True,
    )
    c_generic_expired = Coupon(
        code="EXPIRED10",
        description="Expired offer",
        coupon_type="generic",
        discount_type="flat",
        discount_value=100.0,
        expiry_date=now - timedelta(days=1),
        is_active=True,
    )
    c_generic_future = Coupon(
        code="FUTURE10",
        description="Upcoming offer",
        coupon_type="generic",
        discount_type="flat",
        discount_value=100.0,
        start_date=now + timedelta(days=2),
        is_active=True,
    )
    c_inf_min = Coupon(
        code="ANANYAVIP",
        description="Influencer VIP offer above ₹2000",
        coupon_type="influencer",
        discount_type="percentage",
        discount_value=15.0,
        min_order_value=2000.0,
        influencer_id=influencer_uuid,
        commission_type="flat",
        commission_value=120.0,
        per_user_limit=1,
        is_active=True,
    )
    db.add_all([
        c_generic_active,
        c_generic_minqty,
        c_generic_bogo,
        c_generic_paused,
        c_generic_archived,
        c_generic_expired,
        c_generic_future,
        c_inf_min,
    ])
    db.commit()

    # 4. GET /discounts/available edge cases
    # 4A: Empty cart (subtotal=0, total_qty=0) -> SAVE20 shows locked (min_order_value=1000)
    avail_empty = client.get("/discounts/available?cart_subtotal=0&total_qty=0")
    assert avail_empty.status_code == 200
    avail_empty_map = {item["code"]: item for item in avail_empty.json()}
    assert set(avail_empty_map.keys()) == {"SAVE20", "BUNDLE2", "BOGO3"}, avail_empty_map.keys()
    assert avail_empty_map["SAVE20"]["is_eligible"] is False
    assert "PAUSED10" not in avail_empty_map
    assert "ARCHIVED10" not in avail_empty_map
    assert "EXPIRED10" not in avail_empty_map
    assert "FUTURE10" not in avail_empty_map
    assert "ANANYA10" not in avail_empty_map
    assert "ANANYAVIP" not in avail_empty_map

    # 4B: Subtotal 799 (1x 50ml) -> SAVE20 disabled with shortfall 201, BUNDLE2 disabled (min_quantity=2)
    avail_low = client.get("/discounts/available?cart_subtotal=799&total_qty=1").json()
    avail_low_map = {item["code"]: item for item in avail_low}
    assert avail_low_map["SAVE20"]["is_eligible"] is False
    assert avail_low_map["SAVE20"]["shortfall"] == 201.0
    assert avail_low_map["SAVE20"]["description"] == "20% off orders above ₹1000 (up to ₹300)"
    assert avail_low_map["BUNDLE2"]["is_eligible"] is False

    # 4C: Subtotal 2098 (1x 50ml + 1x 100ml) -> SAVE20 and BUNDLE2 both eligible
    avail_ok = client.get("/discounts/available?cart_subtotal=2098&total_qty=2").json()
    avail_ok_map = {item["code"]: item for item in avail_ok}
    assert avail_ok_map["SAVE20"]["is_eligible"] is True
    assert avail_ok_map["BUNDLE2"]["is_eligible"] is True
    print("PASS: /discounts/available exposes only active non-expired generic coupons with conditions & descriptions")

    # 5. POST /discounts/apply edge cases (authoritative PriceConfig, subtle warnings, influencer validation)
    # 5A: Empty cart rejected
    r_empty = client.post("/discounts/apply", json={"code": "SAVE20", "items": []})
    assert r_empty.json()["valid"] is False
    assert r_empty.json()["reason"] == "empty_cart"

    # 5B: Influencer coupon with unmet min_order_value -> subtle warning!
    r_inf_low = client.post(
        "/discounts/apply",
        json={
            "code": "ANANYAVIP",
            "session_id": str(session_a.id),
            "items": [{"size": "50ml", "price": 799.0, "qty": 1}],
        },
    ).json()
    assert r_inf_low["valid"] is False
    assert r_inf_low["reason"] == "min_order_not_met"
    assert r_inf_low["is_subtle_warning"] is True
    assert r_inf_low["shortfall"] == 1201.0

    # 5C: Spoofed client price on 50ml is ignored because server uses PriceConfig (799.0)!
    r_spoof = client.post(
        "/discounts/apply",
        headers=customer_a_headers,
        json={
            "code": "SAVE20",
            "session_id": str(session_a.id),
            "items": [{"size": "50ml", "price": 5000.0, "qty": 1}],
        },
    ).json()
    assert r_spoof["valid"] is False
    assert r_spoof["reason"] == "min_order_not_met"
    assert r_spoof["subtotal"] == 799.0

    # 5D: Valid percentage coupon with ceiling cap (20% of 2098 = 419.6 -> capped at 300)
    r_save = client.post(
        "/discounts/apply",
        headers=customer_a_headers,
        json={
            "code": "save20",
            "session_id": str(session_a.id),
            "items": [
                {"size": "50ml", "price": 799.0, "qty": 1},
                {"size": "100ml", "price": 1299.0, "qty": 1},
            ],
        },
    ).json()
    assert r_save["valid"] is True
    assert r_save["discount_amount"] == 300.0
    assert r_save["new_subtotal"] == 1798.0

    # 5E: BOGO coupon (2x 50ml + 1x 100ml -> cheapest 1 item free = 799) & subtle fail when < 3 items
    r_bogo_fail = client.post(
        "/discounts/apply",
        json={"code": "BOGO3", "items": [{"size": "100ml", "price": 1299.0, "qty": 2}]},
    ).json()
    assert r_bogo_fail["valid"] is False
    assert r_bogo_fail["reason"] == "bogo_not_met"
    assert r_bogo_fail["is_subtle_warning"] is True

    r_bogo_ok = client.post(
        "/discounts/apply",
        json={
            "code": "BOGO3",
            "items": [
                {"size": "50ml", "price": 799.0, "qty": 2},
                {"size": "100ml", "price": 1299.0, "qty": 1},
            ],
        },
    ).json()
    assert r_bogo_ok["valid"] is True
    assert r_bogo_ok["discount_amount"] == 799.0

    # 5F: Paused, archived, expired, future coupons rejected cleanly
    assert client.post("/discounts/apply", json={"code": "PAUSED10", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "inactive"
    assert client.post("/discounts/apply", json={"code": "ARCHIVED10", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "not_found"
    assert client.post("/discounts/apply", json={"code": "EXPIRED10", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "expired"
    assert client.post("/discounts/apply", json={"code": "FUTURE10", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "not_started"
    print("PASS: /discounts/apply validates rules, uses PriceConfig, BOGO, and emits subtle warnings for condition shortfalls")

    # 6. Per-User Limit (1x per user) & Commission Attribution + Influencer Payouts Ledger
    # Customer A places order with SAVE20 (1x per user) and pays
    order_1 = Order(
        user_id=customer_a.id,
        session_id=session_a.id,
        address_id=address_a.id,
        total_amount=2098.0,
        delivery_charge=0.0,
        discount_amount=300.0,
        coupon_id=c_generic_active.id,
        coupon_code=c_generic_active.code,
        payable_amount=1798.0,
        status="payment_completed",
    )
    db.add(order_1)
    db.commit()
    db.refresh(order_1)

    redemption_1 = record_coupon_redemption(
        db=db,
        coupon_id=c_generic_active.id,
        order_id=order_1.id,
        user_id=customer_a.id,
        order_subtotal=2098.0,
        discount_amount=300.0,
    )
    # Idempotency check: second call for same order_id must NOT double count usage_count
    redemption_1_dup = record_coupon_redemption(
        db=db,
        coupon_id=c_generic_active.id,
        order_id=order_1.id,
        user_id=customer_a.id,
        order_subtotal=2098.0,
        discount_amount=300.0,
    )
    assert redemption_1_dup.id == redemption_1.id
    db.refresh(c_generic_active)
    assert c_generic_active.usage_count == 1
    assert not hasattr(redemption_1, "commission_payout_status")
    assert not hasattr(redemption_1, "payout_notes")

    # Note: /discounts/available STILL lists SAVE20 (no per_user_limit filtering on listing),
    # while POST /discounts/apply rejects Customer A with "already_used" (via JWT or session_id)
    avail_after_use = {c["code"] for c in client.get("/discounts/available?cart_subtotal=2098&total_qty=2").json()}
    assert "SAVE20" in avail_after_use

    r_reused = client.post(
        "/discounts/apply",
        headers=customer_a_headers,
        json={"code": "SAVE20", "items": [{"size": "100ml", "price": 1299.0, "qty": 1}]},
    ).json()
    assert r_reused["valid"] is False
    assert r_reused["reason"] == "already_used"
    assert "already used" in r_reused["message"].lower()

    # Customer B (different user) CAN still apply SAVE20
    session_b = UserSession(user_id=customer_b.id, current_stage="cart")
    db.add(session_b)
    db.commit()
    db.refresh(session_b)
    r_user_b = client.post(
        "/discounts/apply",
        json={"code": "SAVE20", "session_id": str(session_b.id), "items": [{"size": "100ml", "price": 1299.0, "qty": 1}]},
    ).json()
    assert r_user_b["valid"] is True

    # Multi-use per user (per_user_limit=2): BUNDLE2 allows 2 uses for Customer A, blocks on 3rd
    order_b1 = Order(
        user_id=customer_a.id, session_id=session_a.id, address_id=address_a.id,
        total_amount=2098.0, delivery_charge=0.0, discount_amount=250.0,
        coupon_id=c_generic_minqty.id, coupon_code=c_generic_minqty.code,
        payable_amount=1848.0, status="payment_completed",
    )
    order_b2 = Order(
        user_id=customer_a.id, session_id=session_a.id, address_id=address_a.id,
        total_amount=2098.0, delivery_charge=0.0, discount_amount=250.0,
        coupon_id=c_generic_minqty.id, coupon_code=c_generic_minqty.code,
        payable_amount=1848.0, status="payment_completed",
    )
    db.add_all([order_b1, order_b2])
    db.commit()
    record_coupon_redemption(db, c_generic_minqty.id, order_b1.id, customer_a.id, 2098.0, 250.0)
    assert client.post(
        "/discounts/apply",
        headers=customer_a_headers,
        json={"code": "BUNDLE2", "items": [{"size": "100ml", "price": 1299.0, "qty": 2}]},
    ).json()["valid"] is True  # 2nd use still allowed
    record_coupon_redemption(db, c_generic_minqty.id, order_b2.id, customer_a.id, 2098.0, 250.0)
    r_bundle_3rd = client.post(
        "/discounts/apply",
        headers=customer_a_headers,
        json={"code": "BUNDLE2", "items": [{"size": "100ml", "price": 1299.0, "qty": 2}]},
    ).json()
    assert r_bundle_3rd["valid"] is False and r_bundle_3rd["reason"] == "already_used"

    # Influencer commissions across ANANYA10 (10% of 1500 = 150) & ANANYAVIP (flat 120)
    ananya10 = db.query(Coupon).filter(Coupon.code == "ANANYA10").first()
    order_inf_1 = Order(
        user_id=customer_a.id,
        session_id=session_a.id,
        address_id=address_a.id,
        total_amount=1500.0,
        delivery_charge=0.0,
        discount_amount=200.0,
        coupon_id=ananya10.id,
        coupon_code=ananya10.code,
        payable_amount=1300.0,
        status="payment_completed",
    )
    order_inf_2 = Order(
        user_id=customer_b.id,
        session_id=session_b.id,
        address_id=address_a.id,
        total_amount=2200.0,
        delivery_charge=0.0,
        discount_amount=330.0,
        coupon_id=c_inf_min.id,
        coupon_code=c_inf_min.code,
        payable_amount=1870.0,
        status="payment_completed",
    )
    db.add_all([order_inf_1, order_inf_2])
    db.commit()

    red_inf_1 = record_coupon_redemption(db, ananya10.id, order_inf_1.id, customer_a.id, 1500.0, 200.0)
    red_inf_2 = record_coupon_redemption(db, c_inf_min.id, order_inf_2.id, customer_b.id, 2200.0, 330.0)
    assert float(red_inf_1.commission_amount) == 150.0
    assert float(red_inf_2.commission_amount) == 120.0

    # Verify total commission earned across multi-coupon redemptions
    inf_perf = next(
        i for i in client.get("/api/promotions/discounts/influencers", headers=ops_headers).json() if i["id"] == influencer_id
    )
    assert inf_perf["total_commission_earned"] == 270.0
    assert inf_perf["total_orders_driven"] == 2
    assert inf_perf["total_revenue_driven"] == 3700.0
    assert "total_commission_paid" not in inf_perf
    assert "pending_payout_amount" not in inf_perf
    print("PASS: Per-user enforcement, idempotent redemptions, and total commission owed calculation verified")

    # 7. Ops Archive / Restore / Pause & Influencer Deactivation Effects on Storefront
    arch_res = client.delete(f"/api/promotions/discounts/coupons/{c_generic_active.id}", headers=ops_headers)
    assert arch_res.status_code == 200
    default_codes = {c["code"] for c in client.get("/api/promotions/discounts/coupons", headers=ops_headers).json()}
    all_codes = {c["code"] for c in client.get("/api/promotions/discounts/coupons?include_deleted=true", headers=ops_headers).json()}
    assert "SAVE20" not in default_codes
    assert "SAVE20" in all_codes
    assert "SAVE20" not in {c["code"] for c in client.get("/discounts/available?cart_subtotal=2098&total_qty=2").json()}

    rest_res = client.patch(f"/api/promotions/discounts/coupons/{c_generic_active.id}/restore", headers=ops_headers)
    assert rest_res.status_code == 200
    assert "SAVE20" in {c["code"] for c in client.get("/discounts/available?cart_subtotal=2098&total_qty=2").json()}

    # Toggle influencer inactive -> influencer coupon stops working on storefront
    tog_inf = client.patch(f"/api/promotions/discounts/influencers/{influencer_id}/toggle", headers=ops_headers)
    assert tog_inf.status_code == 200
    assert tog_inf.json()["is_active"] is False

    r_inf_paused = client.post(
        "/discounts/apply",
        json={"code": "ANANYA10", "items": [{"size": "100ml", "price": 1299.0, "qty": 1}]},
    ).json()
    assert r_inf_paused["valid"] is False
    assert r_inf_paused["reason"] == "influencer_inactive"

    # Toggle influencer back active -> works again
    assert client.patch(f"/api/promotions/discounts/influencers/{influencer_id}/toggle", headers=ops_headers).json()["is_active"] is True
    assert client.post(
        "/discounts/apply",
        json={"code": "ANANYA10", "items": [{"size": "100ml", "price": 1299.0, "qty": 1}]},
    ).json()["valid"] is True

    # 8. DB Table-Level Integrity Constraints Check
    try:
        db.add(
            Coupon(
                code="ananya10",
                coupon_type="influencer",
                discount_type="flat",
                discount_value=50.0,
                influencer_id=customer_a.id,
            )
        )
        db.commit()
        assert False, "Expected IntegrityError for case-insensitive duplicate code"
    except IntegrityError:
        db.rollback()

    try:
        db.add(
            Coupon(
                code="BADGENDB",
                coupon_type="generic",
                discount_type="flat",
                discount_value=50.0,
                influencer_id=customer_a.id,
            )
        )
        db.commit()
        assert False, "Expected IntegrityError when assigning influencer_id to generic coupon"
    except IntegrityError:
        db.rollback()

    try:
        db.add(
            Coupon(
                code="BADLIMITDB",
                coupon_type="generic",
                discount_type="flat",
                discount_value=50.0,
                total_usage_limit=2,
                per_user_limit=4,
            )
        )
        db.commit()
        assert False, "Expected IntegrityError when total_usage_limit < per_user_limit"
    except IntegrityError:
        db.rollback()
    print("PASS: Ops archive/restore, influencer active gating, and DB table constraints verified")

    # 9. Order Evaluation, Global Limit, Pause Toggle, Invalid Payout, & Delete Influencer Cleanup
    mock_details = [{"unit_price": 1299.0, "cart_item": SimpleNamespace(size="100ml", qty=1)}]
    order_eval_ok = _evaluate_discount_and_payable(db, customer_b.id, mock_details, 1299.0, 0.0, "SAVE20")
    assert order_eval_ok["is_coupon_valid"] is True
    assert order_eval_ok["discount_amount"] == 259.8

    order_eval_used = _evaluate_discount_and_payable(db, customer_a.id, mock_details, 1299.0, 0.0, "SAVE20")
    assert order_eval_used["is_coupon_valid"] is False
    assert "already used" in (order_eval_used["coupon_message"] or "").lower()

    # Global usage limit exhaustion
    c_limited = Coupon(
        code="ONCEONLY",
        coupon_type="generic",
        discount_type="flat",
        discount_value=100.0,
        total_usage_limit=1,
        usage_count=1,
        is_active=True,
    )
    db.add(c_limited)
    db.commit()
    assert "ONCEONLY" not in {c["code"] for c in client.get("/discounts/available?cart_subtotal=1299&total_qty=1").json()}
    assert client.post("/discounts/apply", json={"code": "ONCEONLY", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "global_limit_reached"

    # Toggle coupon pause -> hidden from /available and rejected on /apply
    tog_c = client.patch(f"/api/promotions/discounts/coupons/{c_generic_active.id}/toggle", headers=ops_headers)
    assert tog_c.status_code == 200 and tog_c.json()["is_active"] is False
    assert "SAVE20" not in {c["code"] for c in client.get("/discounts/available?cart_subtotal=2098&total_qty=2").json()}
    assert client.post("/discounts/apply", json={"code": "SAVE20", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] == "inactive"

    # Deleting influencer disables linked coupons & blocks storefront use
    del_inf = client.delete(f"/api/promotions/discounts/influencers/{influencer_id}", headers=ops_headers)
    assert del_inf.status_code == 200
    assert client.post("/discounts/apply", json={"code": "ANANYA10", "items": [{"size": "100ml", "price": 1299, "qty": 1}]}).json()["reason"] in ("inactive", "influencer_inactive")

    # Pre-registered affiliate OTP login marks verified=True, grants customer role, retains affiliate role
    res_inf2 = client.post(
        "/api/promotions/discounts/influencers",
        headers=ops_headers,
        json={"name": "Rohan Creator", "phone": "+919999933333", "email": "rohan@creator.in"},
    )
    assert res_inf2.status_code == 201 and res_inf2.json()["is_verified"] is False
    otp_inf = authenticate_user(db, "+919999933333")["user"]
    assert otp_inf.is_verified is True
    assert set(otp_inf.roles) == {"affiliate", "customer"}

    # Centralized users table requires at least one of phone_number or email
    try:
        db.add(User(name="No Identifier"))
        db.commit()
        assert False, "Expected IntegrityError when both phone_number and email are NULL"
    except IntegrityError:
        db.rollback()
    print("PASS: Order evaluation, global cap, pause toggle, affiliate OTP merge, and identifier constraint verified")

    print("\n--- ALL COMPREHENSIVE DISCOUNT & COUPON TESTS PASSED SUCCESSFULLY! ---")


if __name__ == "__main__":
    run_unit_and_api_tests()
