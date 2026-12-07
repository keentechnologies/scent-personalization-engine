from pydantic import BaseModel
from typing import Optional


class OpsLoginRequest(BaseModel):
    username: str
    password: str


class OpsUserResponse(BaseModel):
    id: str
    username: str
    full_name: str
    role_code: str
    email_or_phone: Optional[str] = None

    class Config:
        from_attributes = True


class OpsAuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: OpsUserResponse
