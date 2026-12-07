"""Database tables. Classes because SQLAlchemy mapping needs them (like Prisma `model` blocks).

organizations 1--< workspaces 1--< memberships >--1 users
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ROLES = ("owner", "admin", "member", "viewer")


class Base(DeclarativeBase):
    pass


# Shared column shapes. Postgres generates the UUIDs: ids are not guessable, no extra round trip.
def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))


def created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class Organization(Base):
    """Grouping and billing parent. Holds no documents; does not decide who can read what."""

    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at()


class Workspace(Base):
    """Where the work happens. Documents, chats and the vector index will hang off this."""

    __tablename__ = "workspaces"
    __table_args__ = (UniqueConstraint("organization_id", "name"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at()


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))  # Argon2 hash, set up in L2.1
    created_at: Mapped[datetime] = created_at()


class Membership(Base):
    """Join table: which user is in which workspace, with what role (many-to-many)."""

    __tablename__ = "memberships"
    __table_args__ = (
        CheckConstraint(
            "role in (" + ", ".join(f"'{r}'" for r in ROLES) + ")", name="memberships_role_valid"
        ),
    )

    # Composite primary key: a user can be in a workspace only once.
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    role: Mapped[str] = mapped_column(String(20), default="member", server_default="member")
    created_at: Mapped[datetime] = created_at()
