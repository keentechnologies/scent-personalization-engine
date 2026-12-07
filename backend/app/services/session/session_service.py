from uuid import UUID
from sqlalchemy.orm import Session

from app.models.session import UserSession
from app.models.enums import SessionStatus


def get_active_session(
    db: Session,
    user_id: UUID,
) -> UserSession | None:
    """Return the user's most recent active session, or None."""
    return (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user_id,
            UserSession.status == SessionStatus.ACTIVE,
        )
        .order_by(UserSession.created_at.desc())
        .first()
    )


def get_owned_session(
    db: Session,
    session_id: UUID,
    user_id: UUID,
) -> UserSession | None:
    """Fetch a session only if it belongs to the specified user."""
    return (
        db.query(UserSession)
        .filter(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
        )
        .first()
    )


def create_session(
    db: Session,
    user_id: UUID,
) -> UserSession:
    """Mark any existing active sessions as abandoned and start a fresh session."""
    (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user_id,
            UserSession.status == SessionStatus.ACTIVE,
        )
        .update({"status": SessionStatus.ABANDONED}, synchronize_session=False)
    )

    session = UserSession(
        user_id=user_id,
        current_stage="sensitivity",
        status=SessionStatus.ACTIVE,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def mark_session_completed(
    db: Session,
    session_id: UUID,
    commit: bool = False,
) -> UserSession | None:
    """Mark a session as completed after checkout payment succeeds."""
    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id)
        .first()
    )
    if not session:
        return None

    session.status = SessionStatus.COMPLETED
    session.current_stage = "completed"

    if commit:
        db.commit()
        db.refresh(session)

    return session
