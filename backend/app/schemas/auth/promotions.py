from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PromoLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=1, description="Email address or mobile number")
    password: str = Field(..., min_length=1)


class PromoUserResponse(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    roles: list[str]
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class PromoAuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: PromoUserResponse
