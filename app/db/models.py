from sqlalchemy import (
    BigInteger,
    String,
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

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64))
    full_name: Mapped[str]


class Group(Base):
    __tablename__ = "groups"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    title: Mapped[str]


class Duty(Base):
    __tablename__ = "duties"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.telegram_id"))

    week_start: Mapped[date]
    week_end: Mapped[date]

    status: Mapped[DutyStatus] = mapped_column(Enum(DutyStatus))
