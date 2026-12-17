from datetime import date
from unittest.mock import Mock

import anthropic
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from db.job_repo import JobRepository
from db.settings_repo import SettingsRepository
from db.schema import JobApiParams, Job, Resume, Prompt, Score
from job_agent import scorer
from job_agent.models import ScoreResult


def create_test_job(job_id):
    return Job(
        id=job_id,
        source_job_id=job_id,
        title="Software Engineer",
        company_name="Example Systems",
        employment_type="Full-Time",
        experience_level=["Junior"],
        location=["USA"],
        categories=["Software Development"],
        description="<h2>Responsibilities</h2><p>Develop REST APIs.</p>",
        pub_date=date.today(),
        expiry_date=None,
        application_url="https://example.com/jobs/202",
        source="himalayas",
    )


@pytest.fixture
def setup_scorer(engine, monkeypatch):
    JobApiParams.__table__.create(engine)
    Job.__table__.create(engine)
    Resume.__table__.create(engine)
    Prompt.__table__.create(engine)
    Score.__table__.create(engine)

    monkeypatch.setattr(scorer, "job_repo", JobRepository(engine))
    monkeypatch.setattr(scorer, "settings_repo", SettingsRepository(engine))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test_key")

    with Session(engine) as session:
        job = create_test_job(1)
        terms = JobApiParams(
            source="query",
            param_name="search_terms",
            param_value=["Software Developer"],
        )
        resume = Resume(
            content="Test resume", notes="test notes", version=1, is_active=True
        )
        prompt = Prompt(
            content="Test prompt", is_default=True, version=1, is_active=True
        )

        session.add_all([job, terms, resume, prompt])
        session.commit()


@pytest.mark.parametrize(
    "is_relevant, initial_status, expected_status",
    [
        (True, "new", "new"),
        (False, "new", "declined"),
        (False, "accepted", "accepted"),
    ],
)
def test_successful_score(
    engine, monkeypatch, setup_scorer, is_relevant, initial_status, expected_status
):
    with Session(engine) as session:
        job = session.scalars(select(Job)).one()
        job.review_status = initial_status
        session.commit()

    result = ScoreResult(
        score=0.85, is_relevant=is_relevant, score_details="Good match"
    )
    monkeypatch.setattr(scorer, "score_job", lambda *args: result)
    scorer.run_job_scorer()

    with Session(engine) as session:
        score = session.scalars(select(Score)).one()
        job = session.scalars(select(Job)).one()

        assert score.job_id == 1
        assert score.score == 0.85
        assert job.is_relevant == is_relevant
        assert job.review_status == expected_status
