import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from db.schema import JobApiParams, Job, SearchQuery
from db.job_repo import JobRepository
from db.settings_repo import SettingsRepository
from job_agent import fetcher

HIMALAYAS_JOB = {
    "guid": "himalayas-101",
    "title": "Python Developer",
    "companyName": "Example Technologies",
    "employmentType": "Full Time",
    "locationRestrictions": ["United States"],
    "categories": ["Software Development"],
    "description": "<h2>Responsibilities</h2><p>Develop Python applications.</p>",
    "pubDate": 1796083200,
    "expiryDate": 1798761600,
    "applicationLink": "https://example.com/jobs/101",
}

JOBICY_JOB = {
    "id": 202,
    "jobTitle": "Software Engineer",
    "companyName": "Example Systems",
    "jobType": ["Full-Time"],
    "jobLevel": "Junior",
    "jobGeo": "USA",
    "jobIndustry": ["Software Development"],
    "jobDescription": "<h2>Responsibilities</h2><p>Develop REST APIs.</p>",
    "pubDate": "2026-12-01T00:00:00Z",
    "expiryDate": None,
    "url": "https://example.com/jobs/202",
}


@pytest.fixture
def setup_fetcher(engine, monkeypatch):
    JobApiParams.__table__.create(engine)
    Job.__table__.create(engine)
    SearchQuery.__table__.create(engine)

    monkeypatch.setattr(fetcher, "job_repo", JobRepository(engine))
    monkeypatch.setattr(fetcher, "settings_repo", SettingsRepository(engine))

    with Session(engine) as session:
        terms = JobApiParams(
            source="query",
            param_name="search_terms",
            param_value=["Software Developer"],
        )
        jobicy_limit = JobApiParams(
            source="jobicy",
            param_name="retrieval_limit",
            param_value=["1"],
        )
        himalayas_limit = JobApiParams(
            source="himalayas", param_name="retrieval_limit", param_value=["1"]
        )
        session.add_all([terms, jobicy_limit, himalayas_limit])
        session.commit()


def test_run_job_search(engine, monkeypatch, setup_fetcher):
    def mock_response(request):
        if request.url.host == "himalayas.app":
            return httpx.Response(
                status_code=200, json={"jobs": [HIMALAYAS_JOB], "totalCount": 1}
            )
        elif request.url.host == "jobicy.com":
            return httpx.Response(
                status_code=200, json={"jobs": [JOBICY_JOB], "nextCursor": None}
            )
        else:
            raise ValueError

    transport = httpx.MockTransport(mock_response)
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda: real_client(transport=transport))

    fetcher.run_job_search()
    with Session(engine) as session:
        jobs = session.scalars(select(Job)).all()
        searches = session.scalars(select(SearchQuery)).all()

        assert len(jobs) == 2
        assert len(searches) == 2
        assert {job.source for job in jobs} == {"himalayas", "jobicy"}
        assert all(search.status == "success" for search in searches)
        assert all(search.new_jobs == 1 for search in searches)

    fetcher.run_job_search()
    with Session(engine) as session:
        jobs = session.scalars(select(Job)).all()
        searches = session.scalars(select(SearchQuery)).all()

        assert len(jobs) == 2
        assert len(searches) == 4
        assert all(search.status == "success" for search in searches)
        assert all(search.retrieved_count == 1 for search in searches)
        assert sum(search.new_jobs for search in searches) == 2


def test_job_search_partial_failure(engine, monkeypatch, setup_fetcher):
    with Session(engine) as session:
        stmt = select(JobApiParams).where(
            JobApiParams.source == "himalayas",
            JobApiParams.param_name == "retrieval_limit",
        )
        record = session.scalars(stmt).one()
        record.param_value = ["25"]
        session.commit()

    def mock_response(request):
        if request.url.host == "himalayas.app" and request.url.params["page"] == "1":
            return httpx.Response(
                status_code=200, json={"jobs": [HIMALAYAS_JOB], "totalCount": 1}
            )
        elif request.url.host == "himalayas.app" and request.url.params["page"] == "2":
            return httpx.Response(status_code=500)
        elif request.url.host == "jobicy.com":
            return httpx.Response(
                status_code=200, json={"jobs": [JOBICY_JOB], "nextCursor": None}
            )
        else:
            raise ValueError

    transport = httpx.MockTransport(mock_response)
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda: real_client(transport=transport))

    fetcher.run_job_search()
    with Session(engine) as session:
        jobs = session.scalars(select(Job)).all()
        searches = session.scalars(select(SearchQuery)).all()

        assert len(jobs) == 2
        assert len(searches) == 2
        assert {job.source for job in jobs} == {"himalayas", "jobicy"}
        assert {search.source: search.status for search in searches} == {
            "himalayas": "partial",
            "jobicy": "success",
        }
