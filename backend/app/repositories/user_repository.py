"""Reads and writes for users."""

import secrets

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User


def get_or_create_by_firebase_uid(
    db: Session, *, firebase_uid: str, email: str, nickname: str
) -> User:
    """Return the user for ``firebase_uid``, creating it on first sight.

    Two first requests can race; the UNIQUE key makes the loser re-read.
    """

    user = db.scalar(select(User).where(User.firebase_uid == firebase_uid))
    if user is not None:
        return user
    user = User(firebase_uid=firebase_uid, email=email, nickname=nickname)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return db.scalar(select(User).where(User.firebase_uid == firebase_uid))
    return user


def get_or_create_guest(db: Session, *, firebase_uid: str) -> User:
    """Return the row for an anonymous Firebase uid, creating a guest on first sight."""

    user = db.scalar(select(User).where(User.firebase_uid == firebase_uid))
    if user is not None:
        return user
    user = User(
        firebase_uid=firebase_uid,
        email=None,
        is_guest=True,
        nickname=f"관람객 {secrets.randbelow(10000):04d}",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return db.scalar(select(User).where(User.firebase_uid == firebase_uid))
    return user


def upgrade_guest(db: Session, user: User, *, email: str, nickname: str) -> User:
    """Turn a guest into a member in place, keeping its id and records."""

    if not user.is_guest:
        return user
    user.is_guest = False
    user.email = email
    user.nickname = nickname
    try:
        db.commit()
    except IntegrityError:
        # The email already belongs to another row; merging is not done here.
        db.rollback()
        raise
    return user
