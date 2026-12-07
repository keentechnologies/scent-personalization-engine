from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.dependencies import get_db
from app.core.auth.jwt_security import create_access_token
from app.core.auth.ops_security import hash_password, verify_password, get_current_ops_user
from app.models.ops.user_credentials import OpsUserCredential
from app.models.ops.user_role import OpsUserRoleAssignment
from app.schemas.auth import OpsLoginRequest, OpsAuthResponse, OpsUserResponse

router = APIRouter(
    prefix="/api/ops/auth",
    tags=["ops-auth"]
)


def ensure_ops_schema_and_tables(db: Session):
    """Ensure Ops tables exist in the public schema."""
    from app.models.base import Base
    from app.database import engine
    Base.metadata.create_all(bind=engine)


@router.post("/seed")
def seed_demo_ops_accounts(db: Session = Depends(get_db)):
    """Seed demo Ops credentials for Maker, Checker, and Admin accounts."""
    ensure_ops_schema_and_tables(db)

    demo_accounts = [
        {
            "username": "maker",
            "password": "maker123",
            "full_name": "Standard Floor Maker",
            "role_code": "OPS_MAKER",
            "email_or_phone": "maker@keensprays.internal"
        },
        {
            "username": "checker",
            "password": "checker123",
            "full_name": "Supervisor Checker",
            "role_code": "OPS_CHECKER",
            "email_or_phone": "checker@keensprays.internal"
        },
        {
            "username": "admin",
            "password": "admin123",
            "full_name": "Ops System Administrator",
            "role_code": "OPS_ADMIN",
            "email_or_phone": "admin@keensprays.internal"
        }
    ]

    created = []
    updated = []

    for acc in demo_accounts:
        existing = db.query(OpsUserCredential).filter(
            OpsUserCredential.username == acc["username"]
        ).first()

        if not existing:
            user = OpsUserCredential(
                username=acc["username"],
                password_hash=hash_password(acc["password"]),
                full_name=acc["full_name"],
                role_code=acc["role_code"],
                email_or_phone=acc["email_or_phone"],
                is_active=True
            )
            db.add(user)
            db.flush()

            # Assign role in ops_user_role_assignments
            role_assignment = OpsUserRoleAssignment(
                user_id=user.id,
                role_code=acc["role_code"]
            )
            db.add(role_assignment)
            created.append(acc["username"])
        else:
            # Update password hash and role
            existing.password_hash = hash_password(acc["password"])
            existing.role_code = acc["role_code"]
            existing.full_name = acc["full_name"]
            existing.is_active = True
            updated.append(acc["username"])

    db.commit()

    return {
        "status": "success",
        "message": "Ops demo accounts seeded successfully in public schema",
        "created": created,
        "updated": updated,
        "demo_credentials": [
            {"username": "maker", "password": "maker123", "role": "OPS_MAKER"},
            {"username": "checker", "password": "checker123", "role": "OPS_CHECKER"},
            {"username": "admin", "password": "admin123", "role": "OPS_ADMIN"}
        ]
    }


@router.post("/login", response_model=OpsAuthResponse)
def ops_login(request: OpsLoginRequest, db: Session = Depends(get_db)):
    ensure_ops_schema_and_tables(db)

    user = db.query(OpsUserCredential).filter(
        OpsUserCredential.username == request.username,
        OpsUserCredential.is_active == True
    ).first()

    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Ops username or password"
        )

    token_data = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role_code,
        "is_ops": True
    }

    token = create_access_token(token_data)

    return OpsAuthResponse(
        access_token=token,
        token_type="bearer",
        user=OpsUserResponse(
            id=str(user.id),
            username=user.username,
            full_name=user.full_name,
            role_code=user.role_code,
            email_or_phone=user.email_or_phone
        )
    )


@router.get("/me", response_model=OpsUserResponse)
def get_ops_me(current_user: OpsUserCredential = Depends(get_current_ops_user)):
    return OpsUserResponse(
        id=str(current_user.id),
        username=current_user.username,
        full_name=current_user.full_name,
        role_code=current_user.role_code,
        email_or_phone=current_user.email_or_phone
    )
