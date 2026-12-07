from uuid import UUID
from pydantic import BaseModel


class PincodeCheckRequest(BaseModel):
    pincode: str
    session_id: UUID | None = None


class PincodeCheckResponse(BaseModel):
    success: bool
    valid_pincode: bool = True
    free_delivery: bool = False
    message: str | None = None


class PincodeLookupResponse(BaseModel):
    pincode: str
    city: str
    state: str

    class Config:
        from_attributes = True
