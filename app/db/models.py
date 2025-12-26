from sqlalchemy import (
    ForeignKey,
    Enum,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
import enum
from datetime import date


class Base(DeclarativeBase):
    pass


class DutyStatus(enum.Enum):
    assigned = "assigned"
    replaced = "replaced"
    skipped = "skipped"
    completed = "completed"


class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(primary_key=True, unique=True)  # Teleg
    username: Mapped[str] = mapped_column(nullable=True)
    full_name: Mapped[str] = mapped_column(nullable=False)


class Group(Base):
    __tablename__ = "groups"

    telegram_id: Mapped[int] = mapped_column(primary_key=True, unique=True)  # Teleg
    title: Mapped[str] = mapped_column(nullable=True)


class Duty(Base):
    __tablename__ = "duties"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.telegram_id"))

    week_start: Mapped[date] = mapped_column(nullable=True)
    week_end: Mapped[date] = mapped_column(nullable=True)

    status: Mapped[DutyStatus] = mapped_column(Enum(DutyStatus))


class GroupUser(Base):
    __tablename__ = "group_users"

    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.telegram_id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        primary_key=True,
    )
