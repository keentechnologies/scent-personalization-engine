from pydantic import BaseModel
from typing import Optional


class CreateOpsUserRequest(BaseModel):
    username: str
    password: str
    full_name: str
    role_code: str  # OPS_MAKER, OPS_CHECKER, OPS_ADMIN
    email_or_phone: Optional[str] = None


class UpdateOpsUserRoleRequest(BaseModel):
    role_code: str


class UpdateOpsUserStatusRequest(BaseModel):
    is_active: bool


class OpsUserDetailResponse(BaseModel):
    id: str
    username: str
    full_name: str
    role_code: str
    is_active: bool
    email_or_phone: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True
