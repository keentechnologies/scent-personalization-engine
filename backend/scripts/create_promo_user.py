"""CLI utility to create or update a Promotions Portal user with a hashed password.

Usage examples:
    python scripts/create_promo_user.py --email admin@scent.in --name "Super Admin" --role admin
    python scripts/create_promo_user.py --phone +919876543210 --name "Promo Lead" --role promo_admin --password "..."
"""

import argparse
import getpass
import sys
from pathlib import Path

# Ensure backend root is importable when running `python scripts/create_promo_user.py`
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import func  # noqa: E402

from app.constants.roles import UserRole  # noqa: E402
from app.core.auth.ops_security import hash_password  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.auth.role_service import assign_role, ensure_roles_seeded  # noqa: E402


INTERNAL_ROLES = [
    UserRole.ADMIN.value,
    UserRole.PROMO_ADMIN.value,
    UserRole.OPS_ADMIN.value,
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or update an internal Promotions Portal user in centralized `users` + `user_roles`."
    )
    parser.add_argument("--email", type=str, default=None, help="User email address")
    parser.add_argument("--phone", type=str, default=None, help="User E.164 phone number (e.g. +919876543210)")
    parser.add_argument("--name", type=str, default=None, help="Display name")
    parser.add_argument(
        "--role",
        required=True,
        choices=INTERNAL_ROLES,
        help="Role code to assign (admin, promo_admin, ops_admin)",
    )
    parser.add_argument(
        "--password",
        type=str,
        default=None,
        help="Plaintext password (if omitted, prompts securely via stdin)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    email = args.email.strip() if args.email else None
    phone = args.phone.strip() if args.phone else None

    if not email and not phone:
        print("Error: provide at least --email or --phone.", file=sys.stderr)
        return 1

    password = args.password
    if not password:
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Error: passwords do not match.", file=sys.stderr)
            return 1

    if len(password) < 6:
        print("Error: password must be at least 6 characters.", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        ensure_roles_seeded(db)

        user_by_email = (
            db.query(User).filter(func.lower(User.email) == email.lower()).first()
            if email
            else None
        )
        user_by_phone = (
            db.query(User).filter(User.phone_number == phone).first()
            if phone
            else None
        )

        if user_by_email and user_by_phone and user_by_email.id != user_by_phone.id:
            print(
                "Error: --email and --phone belong to two different existing users.",
                file=sys.stderr,
            )
            return 1

        user = user_by_email or user_by_phone
        action = "Updated"
        if user:
            if email:
                user.email = email
            if phone:
                user.phone_number = phone
            if args.name:
                user.name = args.name.strip()
            user.password_hash = hash_password(password)
            user.is_active = True
            user.is_deleted = False
            user.is_verified = True
        else:
            action = "Created"
            user = User(
                email=email,
                phone_number=phone,
                name=args.name.strip() if args.name else None,
                password_hash=hash_password(password),
                is_active=True,
                is_deleted=False,
                is_verified=True,
            )
            db.add(user)
            db.flush()

        assign_role(db, user, args.role)
        db.commit()
        db.refresh(user)

        print(
            f"{action} user {user.id} | email={user.email} | phone={user.phone_number} | roles={user.roles}"
        )
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
