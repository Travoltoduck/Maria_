import enum
from datetime import UTC, datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class ApplicationState(enum.StrEnum):
    CONSENT = "consent"
    QUIZ = "quiz"
    TIEBREAK = "tiebreak"
    AWAITING_PHOTO = "awaiting_photo"
    IN_WORK = "in_work"
    RESULT_SENT = "result_sent"
    HANDOFF = "handoff"
    ABANDONED = "abandoned"
    DELETED = "deleted"


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(160))
    source: Mapped[str] = mapped_column(String(32), default="direct", index=True)
    state: Mapped[str] = mapped_column(String(32), default=ApplicationState.CONSENT.value)
    answers: Mapped[list[str]] = mapped_column(JSON, default=list)
    scores: Mapped[dict[str, int]] = mapped_column(
        JSON,
        default=lambda: {key: 0 for key in ("fine", "tired", "deform", "muscular")},
    )
    tied_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    result_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    original_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    visualization_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    visualization_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    admin_chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    admin_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    quiz_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    photo_received_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    result_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    handoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user_reminder_sent: Mapped[int] = mapped_column(Integer, default=0)
    admin_reminder_sent: Mapped[int] = mapped_column(Integer, default=0)
    overdue_notice_sent: Mapped[int] = mapped_column(Integer, default=0)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int | None] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=True
    )
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    source: Mapped[str] = mapped_column(String(32), default="direct", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


Index(
    "ix_active_application_user",
    Application.user_id,
    Application.state,
)
