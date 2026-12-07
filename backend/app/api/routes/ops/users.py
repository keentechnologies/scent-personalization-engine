from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.auth.ops_security import require_ops_role, hash_password
from app.models.ops.user_credentials import OpsUserCredential
from app.models.ops.user_role import OpsUserRoleAssignment
from app.schemas.ops_user_management import (
    CreateOpsUserRequest,
    UpdateOpsUserRoleRequest,
    UpdateOpsUserStatusRequest,
    OpsUserDetailResponse
)

router = APIRouter(
    prefix="/api/ops/users",
    tags=["ops-user-management"]
)


@router.get("", response_model=list[OpsUserDetailResponse])
def list_all_ops_users(
    db: Session = Depends(get_db),
    admin_user: OpsUserCredential = Depends(require_ops_role(["OPS_ADMIN"]))
):
    users = db.query(OpsUserCredential).order_by(OpsUserCredential.created_at.desc()).all()
    return [
        OpsUserDetailResponse(
            id=str(u.id),
            username=u.username,
            full_name=u.full_name,
            role_code=u.role_code,
            is_active=u.is_active,
            email_or_phone=u.email_or_phone,
            created_at=u.created_at.isoformat() if u.created_at else ""
        )
        for u in users
    ]


@router.post("", response_model=OpsUserDetailResponse, status_code=status.HTTP_201_CREATED)
def create_ops_user(
    request: CreateOpsUserRequest,
    db: Session = Depends(get_db),
    admin_user: OpsUserCredential = Depends(require_ops_role(["OPS_ADMIN"]))
):
    # Admin accounts can only be created via backend manual seeding
    if request.role_code == "OPS_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin accounts cannot be created from the dashboard. Admin accounts are created via backend manual seeding only."
        )

    if request.role_code not in ["OPS_MAKER", "OPS_CHECKER"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role_code. Must be OPS_MAKER (Floor Worker) or OPS_CHECKER (Supervisor)."
        )

    # Check existing username
    existing = db.query(OpsUserCredential).filter(
        OpsUserCredential.username == request.username
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{request.username}' already exists."
        )

    new_user = OpsUserCredential(
        username=request.username,
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        role_code=request.role_code,
        email_or_phone=request.email_or_phone,
        is_active=True
    )
    db.add(new_user)
    db.flush()

    # Assign role
    role_assignment = OpsUserRoleAssignment(
        user_id=new_user.id,
        role_code=request.role_code
    )
    db.add(role_assignment)

    db.commit()
    db.refresh(new_user)

    return OpsUserDetailResponse(
        id=str(new_user.id),
        username=new_user.username,
        full_name=new_user.full_name,
        role_code=new_user.role_code,
        is_active=new_user.is_active,
        email_or_phone=new_user.email_or_phone,
        created_at=new_user.created_at.isoformat() if new_user.created_at else ""
    )


@router.patch("/{user_id}/status", response_model=OpsUserDetailResponse)
def update_user_status(
    user_id: str,
    request: UpdateOpsUserStatusRequest,
    db: Session = Depends(get_db),
    admin_user: OpsUserCredential = Depends(require_ops_role(["OPS_ADMIN"]))
):
    user = db.query(OpsUserCredential).filter(
        OpsUserCredential.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ops user not found"
        )

    # Prevent suspending yourself
    if str(user.id) == str(admin_user.id) and not request.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot suspend your own logged-in admin account"
        )

    user.is_active = request.is_active
    db.commit()
    db.refresh(user)

    return OpsUserDetailResponse(
        id=str(user.id),
        username=user.username,
        full_name=user.full_name,
        role_code=user.role_code,
        is_active=user.is_active,
        email_or_phone=user.email_or_phone,
        created_at=user.created_at.isoformat() if user.created_at else ""
    )


@router.patch("/{user_id}/role", response_model=OpsUserDetailResponse)
def update_user_role(
    user_id: str,
    request: UpdateOpsUserRoleRequest,
    db: Session = Depends(get_db),
    admin_user: OpsUserCredential = Depends(require_ops_role(["OPS_ADMIN"]))
):
    if request.role_code == "OPS_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign Admin role from dashboard. Admin accounts are created via backend manual seeding only."
        )

    if request.role_code not in ["OPS_MAKER", "OPS_CHECKER"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role_code. Must be OPS_MAKER or OPS_CHECKER."
        )

    user = db.query(OpsUserCredential).filter(
        OpsUserCredential.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ops user not found"
        )

    if user.role_code == "OPS_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change role of an Admin account from dashboard."
        )

    user.role_code = request.role_code

    role_assignment = OpsUserRoleAssignment(
        user_id=user.id,
        role_code=request.role_code
    )
    db.add(role_assignment)

    db.commit()
    db.refresh(user)

    return OpsUserDetailResponse(
        id=str(user.id),
        username=user.username,
        full_name=user.full_name,
        role_code=user.role_code,
        is_active=user.is_active,
        email_or_phone=user.email_or_phone,
        created_at=user.created_at.isoformat() if user.created_at else ""
    )


@router.delete("/{user_id}")
def delete_ops_user(
    user_id: str,
    db: Session = Depends(get_db),
    admin_user: OpsUserCredential = Depends(require_ops_role(["OPS_ADMIN"]))
):
    user = db.query(OpsUserCredential).filter(
        OpsUserCredential.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ops user not found"
        )

    if str(user.id) == str(admin_user.id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own logged-in admin account"
        )

    username = user.username
    db.delete(user)
    db.commit()

    return {
        "status": "success",
        "message": f"User '{username}' deleted successfully."
    }
