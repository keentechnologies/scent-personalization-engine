from uuid import UUID
from typing import Optional
from sqlalchemy.orm import Session

from app.models.address import Address, UserAddress
from app.schemas.address import AddressCreate, AddressUpdate


def get_user_address(db: Session, user_id: UUID, address_id: UUID) -> Optional[Address]:
    """
    Fetches a single non-deleted address owned by the given user.
    """
    return (
        db.query(Address)
        .join(UserAddress, UserAddress.address_id == Address.id)
        .filter(
            Address.id == address_id,
            UserAddress.user_id == user_id,
            Address.deleted == False,
        )
        .first()
    )


def get_user_addresses(db: Session, user_id: UUID) -> list[dict]:
    """
    Fetches all non-deleted saved addresses for a user.
    """
    results = (
        db.query(Address, UserAddress.is_default)
        .join(UserAddress, UserAddress.address_id == Address.id)
        .filter(UserAddress.user_id == user_id, Address.deleted == False)
        .order_by(UserAddress.created_at.desc())
        .all()
    )
    return [
        {
            "id": addr.id,
            "consignee_name": addr.consignee_name,
            "phone_number": addr.phone_number,
            "secondary_phone_number": addr.secondary_phone_number,
            "address_type": addr.address_type,
            "address_line_1": addr.address_line_1,
            "address_line_2": addr.address_line_2,
            "city": addr.city,
            "state": addr.state,
            "pincode": addr.pincode,
            "is_default": is_default,
        }
        for addr, is_default in results
    ]


def create_address(db: Session, user_id: UUID, payload: AddressCreate) -> Address:
    """
    Creates a new address and flags it as default.
    """
    # 1. Set all other addresses for this user to is_default = False
    db.query(UserAddress).filter(UserAddress.user_id == user_id).update({"is_default": False})
    db.flush()

    # 2. Insert Address
    addr = Address(
        consignee_name=payload.consignee_name,
        phone_number=payload.phone_number,
        secondary_phone_number=payload.secondary_phone_number,
        address_type=payload.address_type,
        address_line_1=payload.address_line_1,
        address_line_2=payload.address_line_2,
        city=payload.city,
        state=payload.state,
        pincode=payload.pincode,
        deleted=False,
    )
    db.add(addr)
    db.flush()

    # 3. Create mapping
    user_addr = UserAddress(
        user_id=user_id,
        address_id=addr.id,
        is_default=True,
    )
    db.add(user_addr)
    
    db.commit()
    return addr


def update_address(
    db: Session,
    user_id: UUID,
    address_id: UUID,
    payload: AddressUpdate,
) -> Optional[tuple[Address, bool]]:
    """
    Updates an address via copy-on-edit so historical orders keep the original snapshot.
    Soft-deletes the old Address row, inserts a new Address row, and repoints UserAddress.
    """
    mapping = (
        db.query(UserAddress)
        .filter(UserAddress.user_id == user_id, UserAddress.address_id == address_id)
        .first()
    )
    if not mapping:
        return None

    old_addr = db.query(Address).filter(Address.id == address_id, Address.deleted == False).first()
    if not old_addr:
        return None

    old_addr.deleted = True
    new_addr = Address(**payload.model_dump(), deleted=False)
    db.add(new_addr)
    db.flush()

    mapping.address_id = new_addr.id
    db.commit()
    return new_addr, mapping.is_default


def delete_address(db: Session, user_id: UUID, address_id: UUID) -> bool:
    """
    Soft-deletes the address by setting 'deleted = True'.
    Deletes the UserAddress mapping row to remove it from the user's address book view,
    but retains the Address row in the DB so historical orders can still reference it.
    """
    mapping = (
        db.query(UserAddress)
        .filter(UserAddress.user_id == user_id, UserAddress.address_id == address_id)
        .first()
    )
    if not mapping:
        return False

    addr = db.query(Address).filter(Address.id == address_id).first()
    was_default = mapping.is_default

    # 1. Soft-delete the address row
    if addr:
        addr.deleted = True
        db.flush()

    # 2. Delete the mapping row so it detaches from the user profile
    db.delete(mapping)
    db.flush()

    # If deleted default, fallback to next recent address
    if was_default:
        next_default = (
            db.query(UserAddress)
            .filter(UserAddress.user_id == user_id)
            .order_by(UserAddress.created_at.desc())
            .first()
        )
        if next_default:
            next_default.is_default = True
            db.flush()

    db.commit()
    return True
