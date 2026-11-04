# Standard library imports for timestamp recording
from datetime import datetime

# SQLAlchemy schema constructs and column data types
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
)
# SQLAlchemy 2.0 type-annotated declarative primitives
from sqlalchemy.orm import Mapped, mapped_column

# Declarative Base imported from the application's core models module
from app.models.base import Base


class User(Base):
    """
    Database model representing application user accounts.

    Maintains credentials, role-based access control (RBAC), multi-factor
    authentication state, and linkage to employee profiles.
    """

    # Explicit database table name in the relational schema
    __tablename__ = "users"

    # Primary key identifier for the user account (e.g., 'USR-0001')
    user_id: Mapped[str] = mapped_column(
        String(10), primary_key=True
    )

    # 1:1 foreign key referencing the underlying Employee record
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        unique=True,
        nullable=False,
    )

    # Unique login credential identifier (e.g., email or unique handle)
    username: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    # Cryptographically hashed password string (e.g., argon2 / bcrypt output)
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    # Authorization role for RBAC permissions (e.g., 'ADMIN', 'HR', 'EMPLOYEE')
    role: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    # Account activation flag; inactive users are blocked from authentication
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    # Multi-Factor Authentication enforcement indicator
    mfa_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    # Audit timestamp tracking the most recent successful login session
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # Audit timestamp recording when the account was provisioned
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )

    # Performance and filtering indexes for common query access paths
    __table_args__ = (
        Index("ix_users_employee_id", "employee_id"),
        Index("ix_users_role", "role"),
        Index("ix_users_is_active", "is_active"),
    )