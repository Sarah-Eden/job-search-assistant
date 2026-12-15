from typing import Optional
from datetime import date, datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import (
    ForeignKey,
    Boolean,
    String,
    Integer,
    Float,
    Text,
    JSON,
    Date,
    DateTime,
    Enum,
    false,
    func,
    UniqueConstraint,
    Index,
    text,
)


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "job_postings"
    __table_args__ = (UniqueConstraint("source", "source_job_id"),)
    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    source: Mapped[str] = mapped_column(String(255))
    source_job_id: Mapped[str] = mapped_column(String(255))
    title: Mapped[Optional[str]] = mapped_column(String(255))
    company_name: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    employment_type: Mapped[Optional[str]] = mapped_column(String(255))
    experience_level: Mapped[Optional[list]] = mapped_column(JSON)
    location: Mapped[Optional[list]] = mapped_column(JSON)
    categories: Mapped[Optional[list]] = mapped_column(JSON)
    pub_date: Mapped[Optional[date]] = mapped_column(Date)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date)
    application_url: Mapped[str] = mapped_column(Text)
    is_relevant: Mapped[Optional[bool]] = mapped_column(Boolean)
    review_status: Mapped[str] = mapped_column(
        Enum("new", "accepted", "declined", name="review_status"), server_default="new"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    score: Mapped[Optional["Score"]] = relationship(back_populates="job")
    application: Mapped[Optional["Application"]] = relationship(back_populates="job")


class Score(Base):
    __tablename__ = "job_scores"
    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id"), unique=True)
    score: Mapped[float] = mapped_column(Float)
    score_details: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    job: Mapped["Job"] = relationship(back_populates="score")
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id"))
    prompt_id: Mapped[int] = mapped_column(ForeignKey("prompts.id"))
    model: Mapped[str] = mapped_column(String(255))


class Application(Base):
    __tablename__ = "applications"
    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id"))
    portal_available: Mapped[Optional[bool]] = mapped_column(Boolean)
    date_applied: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        Enum(
            "pending",
            "applied",
            "interviewing",
            "rejected",
            "withdrawn",
            name="application_status",
        ),
        nullable=False,
        server_default="pending",
    )
    response_received: Mapped[bool] = mapped_column(Boolean, default=False)
    response_date: Mapped[Optional[date]] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, onupdate=func.now()
    )
    job: Mapped["Job"] = relationship(back_populates="application")


class CoverLetter(Base):
    __tablename__ = "cover_letters"
    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id"))
    letter_text: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer)
    ai_model: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SearchQuery(Base):
    __tablename__ = "search_queries"
    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    query_text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(255))
    parameters: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(
        Enum("success", "error", "partial", name="search_query_status")
    )
    retrieved_count: Mapped[int] = mapped_column(Integer)
    provider_total_matches: Mapped[Optional[int]] = mapped_column(Integer)
    new_jobs: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class JobApiParams(Base):
    __tablename__ = "job_api_params"
    source: Mapped[str] = mapped_column(String(255), primary_key=True)
    param_name: Mapped[str] = mapped_column(String(255), primary_key=True)
    param_value: Mapped[Optional[list]] = mapped_column(JSON)
    accepted_values: Mapped[Optional[dict]] = mapped_column(JSON)


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (
        Index(
            "resumes_one_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer, unique=True)
    content: Mapped[str] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Prompt(Base):
    __tablename__ = "prompts"
    __table_args__ = (
        UniqueConstraint("is_default", "version"),
        Index(
            "prompts_one_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    is_default: Mapped[bool] = mapped_column(Boolean, server_default=false())
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
