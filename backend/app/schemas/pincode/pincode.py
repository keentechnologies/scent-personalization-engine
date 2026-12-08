from uuid import UUID
from pydantic import BaseModel


class PincodeCheckRequest(BaseModel):
    pincode: str
    session_id: UUID | None = None


class PincodeCheckResponse(BaseModel):
    success: bool
    valid_pincode: bool = True
    free_delivery: bool = False
    delivery_charge: float = 0.0
    delivery_discount: float = 0.0
    message: str | None = None


class PincodeLookupResponse(BaseModel):
    pincode: str
    city: str
    state: str

    class Config:
        from_attributes = True
