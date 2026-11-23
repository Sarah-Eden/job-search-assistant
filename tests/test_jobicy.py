import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from job_agent import jobicy
from db.schema import JobApiParams
from unittest.mock import patch


def test_update_jobicy_accepted_values(engine, monkeypatch):
    JobApiParams.__table__.create(engine)

    with Session(engine) as session:
        geo = JobApiParams(
            source="jobicy",
            param_name="geo",
            param_value=["usa"],
            accepted_values={"USA": "usa"},
        )
        industry = JobApiParams(
            source="jobicy",
            param_name="industry",
            param_value=["engineer"],
            accepted_values={"Software Engineer": "engineer"},
        )
        session.add_all([geo, industry])
        session.commit()

    monkeypatch.setattr(jobicy, "get_engine", lambda: engine)
    monkeypatch.setattr(
        jobicy,
        "get_industries",
        lambda: {"Software Engineering": "engineer", "DevOps": "admin"},
    )
    monkeypatch.setattr(
        jobicy, "get_locations", lambda: {"USA": "usa", "Canada": "canada"}
    )

    jobicy.update_accepted_values()

    with Session(engine) as session:
        loc = session.scalars(
            select(JobApiParams).where(
                JobApiParams.source == "jobicy", JobApiParams.param_name == "geo"
            )
        ).one()
        ind = session.scalars(
            select(JobApiParams).where(
                JobApiParams.source == "jobicy", JobApiParams.param_name == "industry"
            )
        ).one()

        assert ind.accepted_values == {
            "Software Engineering": "engineer",
            "DevOps": "admin",
        }
        assert loc.accepted_values == {"USA": "usa", "Canada": "canada"}
        assert loc.param_value == ["usa"]
        assert ind.param_value == ["engineer"]


def test_build_search_params():
    terms = JobApiParams(
        source="query",
        param_name="search_terms",
        param_value=["software engineer", "Python developer"],
        accepted_values=None,
    )

    params = [
        JobApiParams(
            source="jobicy",
            param_name="geo",
            param_value=["usa", "ca"],
            accepted_values=None,
        ),
        JobApiParams(
            source="jobicy",
            param_name="industry",
            param_value=["data-science", "healthcare"],
            accepted_values=None,
        ),
        JobApiParams(
            source="jobicy",
            param_name="retrieval_limit",
            param_value=["100"],
            accepted_values=None,
        ),
    ]

    params2 = [
        JobApiParams(
            source="jobicy",
            param_name="geo",
            param_value=["usa"],
            accepted_values=None,
        ),
        JobApiParams(
            source="jobicy",
            param_name="retrieval_limit",
            param_value=["100"],
            accepted_values=None,
        ),
    ]

    search_terms, limit = jobicy.build_search_params(terms, params)

    assert limit == 100
    assert len(search_terms) == 8
    assert (
        len({(item["tag"], item["geo"], item["industry"]) for item in search_terms})
        == 8
    )

    search_terms2, limit2 = jobicy.build_search_params(terms, params2)
    assert len(search_terms2) == 2


def test_jobicy_pagination():
    requested_cursors = []

    def mock_response(request):
        cursor = request.url.params.get("cursor")
        requested_cursors.append(cursor)

        if cursor is None:
            return httpx.Response(
                200,
                json={
                    "jobs": [{"guid": "test-job"}] * 100,
                    "nextCursor": "cursor-2",
                },
            )

        return httpx.Response(
            200,
            json={
                "jobs": [{"guid": "test-job"}] * 25,
                "nextCursor": None,
            },
        )

    transport = httpx.MockTransport(mock_response)

    real_client = httpx.Client

    with patch(
        "job_agent.jobicy.httpx.Client",
        side_effect=lambda: real_client(transport=transport),
    ):
        results = jobicy.get_jobicy_jobs([{"tag": "python developer"}], 125)

    assert requested_cursors == [None, "cursor-2"]
    assert len(results) == 1
    assert len(results[0]["jobs"]) == 125
    assert results[0]["outcome"] == "success"
    assert results[0]["total_jobs"] is None


def test_jobicy_partial_failure():
    requested_cursor = []

    def mock_response(request):
        cursor = request.url.params.get("cursor")
        requested_cursor.append(cursor)

        if cursor == "cursor-2":
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={"jobs": [{"guid": "test-job"}] * 100, "nextCursor": "cursor-2"},
        )

    transport = httpx.MockTransport(mock_response)
    real_client = httpx.Client

    with patch(
        "job_agent.jobicy.httpx.Client",
        side_effect=lambda: real_client(transport=transport),
    ):
        results = jobicy.get_jobicy_jobs([{"tag": "python developer"}], 125)

    assert requested_cursor == [None, "cursor-2"]
    assert len(results) == 1
    assert len(results[0]["jobs"]) == 100
    assert results[0]["outcome"] == "partial"
