import logging
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from routes import app, get_settings_repository
from db.settings_repo import SettingsRepository
from db.schema import JobApiParams, Base, Resume, Prompt
from sqlalchemy.orm import Session


@pytest.fixture
def settings_db(engine):
    Base.metadata.create_all(
        engine, tables=[JobApiParams.__table__, Resume.__table__, Prompt.__table__]
    )
    country = JobApiParams(
        source="himalayas",
        param_name="country",
        param_value=["US"],
        accepted_values=None,
    )
    seniority = JobApiParams(
        source="himalayas",
        param_name="seniority",
        param_value=None,
        accepted_values=[
            "Entry-level",
            "Mid-level",
            "Senior",
            "Manager",
            "Director",
            "Executive",
        ],
    )

    prompt = Prompt(version=1, content="test 1", is_default=True, is_active=True)

    with Session(engine) as session:
        session.add_all([country, seniority, prompt])
        session.commit()

    return engine


@pytest.fixture
def client(settings_db):
    def get_test_settings_repository():
        return SettingsRepository(settings_db)

    app.dependency_overrides[get_settings_repository] = get_test_settings_repository

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_settings_repository, None)


def test_update_search_params_success(client, settings_db):
    response = client.patch(
        "/settings/search_params/himalayas",
        json={"country": ["CA"], "seniority": ["Entry-level"]},
    )
    assert response.status_code == 200

    with Session(settings_db) as session:
        stmt = select(JobApiParams).where(JobApiParams.source == "himalayas")
        app = list(session.scalars(stmt))
        records = {record.param_name: record for record in app}

        assert records["country"].param_value == ["CA"]
        assert records["seniority"].param_value == ["Entry-level"]


def test_update_search_params_invalid(client, settings_db):
    response = client.patch(
        "/settings/search_params/himalayas", json={"country": ["CA"], "geo": ["US"]}
    )
    assert response.status_code == 400

    with Session(settings_db) as session:
        stmt = select(JobApiParams).where(JobApiParams.source == "himalayas")
        app = list(session.scalars(stmt))
        records = {record.param_name: record for record in app}

        assert records["country"].param_value == ["US"]


def test_resume_functionality(client):
    client.post(
        "/settings/resumes", json={"resume": "test content", "notes": "test notes"}
    )
    client.post("/settings/resumes", json={"resume": "test content 2"})

    response = client.get("/settings/resumes")
    resume_list = response.json()
    assert len(resume_list) == 2
    assert resume_list[1]["version"] == 1
    assert resume_list[1]["is_active"] == False
    assert resume_list[0]["version"] == 2
    assert resume_list[0]["is_active"] == True

    resume_id = resume_list[1]["id"]
    client.patch(f"/settings/resumes/{resume_id}")

    response2 = client.get("/settings/resumes")
    resume_list2 = response2.json()
    assert resume_list2[1]["is_active"] == True
    assert resume_list2[0]["is_active"] == False


def test_prompt_functionality(client):
    client.post("/settings/prompts", json={"prompt": "test prompt1"})
    client.post("/settings/prompts", json={"prompt": "test prompt 2"})

    response = client.get("/settings/prompts")
    prompt_list = response.json()
    assert len(prompt_list) == 3

    custom_prompt2 = prompt_list[0]
    custom_prompt1 = prompt_list[1]
    default_prompt = prompt_list[2]
    assert default_prompt["is_default"] == True
    assert custom_prompt1["version"] == 1
    assert custom_prompt1["is_active"] == False
    assert custom_prompt2["version"] == 2
    assert custom_prompt2["is_active"] == True
    assert default_prompt["is_active"] == False

    client.patch(f"/settings/prompts/{default_prompt['id']}")
    response2 = client.get("/settings/prompts")
    prompt_list2 = response2.json()

    assert prompt_list2[2]["is_active"] == True
    assert prompt_list2[0]["is_active"] == False


def test_resume_extraction(client):
    with open("tests/test_data/sample_resume.pdf", "rb") as file:
        pdf_response = client.post("/settings/resumes/extract", files={"file": file})

    with open("tests/test_data/sample_resume.docx", "rb") as file:
        docx_response = client.post("/settings/resumes/extract", files={"file": file})

    with open("tests/test_data/sample_resume.txt", "rb") as file:
        txt_response = client.post("/settings/resumes/extract", files={"file": file})

    invalid_pdf = client.post(
        "/settings/resumes/extract", files={"file": ("invalid.pdf", b"Not a valid PDF")}
    )
    assert "Alex Morgan" in pdf_response.json()["resume_text"]
    assert "Alex Morgan" in docx_response.json()["resume_text"]
    assert txt_response.status_code == 415
    assert invalid_pdf.status_code == 422


def test_db_error(client, monkeypatch, caplog):
    def fail_update(*args, **kwargs):
        raise OperationalError(None, None, Exception("Database unavailable."))

    monkeypatch.setattr(SettingsRepository, "update_search_params", fail_update)

    response = client.patch(
        "/settings/search_params/himalayas",
        json={"country": ["CA"], "seniority": ["Entry-level"]},
    )
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert any(
        record.name == "routes"
        and record.levelno == logging.ERROR
        and record.exc_info is not None
        for record in caplog.records
    )
