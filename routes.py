from fastapi import (
    Body,
    FastAPI,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import NoResultFound, SQLAlchemyError
from db.connection import get_engine
from db.job_repo import JobRepository
from db.settings_repo import SettingsRepository
from job_agent.resume_processing import extract_pdf, extract_docx
from job_agent.models import (
    ApplicationUpdate,
    JobHeader,
    JobRecord,
    JobDetailView,
    JobSearchParams,
    JobSearchParamsUpdate,
    ResumeRecord,
    PromptRecord,
)
from datetime import date
from typing import Optional, Literal
import logging
from pathlib import Path

app = FastAPI()
engine = get_engine()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    filename="logs/job_agent.log",
    level=logging.ERROR,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def get_job_repository() -> JobRepository:
    return JobRepository(engine)


def get_settings_repository() -> SettingsRepository:
    return SettingsRepository(engine)


@app.exception_handler(NoResultFound)
async def not_found_handler(request: Request, exc: NoResultFound):
    logger.error(f"Item not found: {request.url.path} params={request.path_params}")
    return JSONResponse(status_code=404, content={"detail": "Item not found"})


@app.exception_handler(SQLAlchemyError)
async def db_error_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"DB error: {request.url.path} params={request.path_params}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/jobs")
def get_jobs(
    repo: JobRepository = Depends(get_job_repository),
    is_relevant: Optional[bool] = None,
    review_status: Optional[Literal["new", "accepted", "declined"]] = None,
    date_type: Optional[Literal["created_at", "pub_date", "expiry_date"]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> list[JobHeader]:

    return repo.get_jobs(
        is_relevant=is_relevant,
        review_status=review_status,
        date_type=date_type,
        start_date=start_date,
        end_date=end_date,
    )


@app.get("/jobs/{job_id}")
def get_job_details(
    job_id: int,
    repo: JobRepository = Depends(get_job_repository),
) -> JobDetailView:
    job, score, application = repo.get_job_details(id=job_id)
    return JobDetailView(job=job, score=score, application=application)


@app.patch("/jobs/{job_id}")
def update_job_status(
    job_id: int,
    review_status: Literal["accepted", "declined"],
    repo: JobRepository = Depends(get_job_repository),
):
    repo.update_job_status(id=job_id, review_status=review_status)


@app.post("/applications/{job_id}")
def create_application(job_id: int, repo: JobRepository = Depends(get_job_repository)):
    repo.create_application(job_id)


@app.patch("/applications/{application_id}")
def update_application(
    application_id: int,
    application_update: ApplicationUpdate,
    repo: JobRepository = Depends(get_job_repository),
):
    repo.update_application(
        application_id=application_id, application_update=application_update
    )


@app.get("/settings/search_params")
def get_job_search_params(
    repo: SettingsRepository = Depends(get_settings_repository),
) -> list[JobSearchParams]:
    return repo.get_all_search_params()


@app.patch("/settings/search_params/{source}")
def update_search_params(
    source: str,
    params_update: JobSearchParamsUpdate,
    repo: SettingsRepository = Depends(get_settings_repository),
):
    try:
        repo.update_search_params(source=source, params_update=params_update)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/settings/resumes")
def get_all_resumes(
    repo: SettingsRepository = Depends(get_settings_repository),
) -> list[ResumeRecord]:
    return repo.get_all_resumes()


@app.post("/settings/resumes")
def add_new_resume(
    resume: str = Body(..., min_length=1, embed=True),
    notes: str | None = Body(None),
    repo: SettingsRepository = Depends(get_settings_repository),
):
    repo.add_resume(resume, notes)


@app.patch("/settings/resumes/{id}")
def activate_resume(
    id: int, repo: SettingsRepository = Depends(get_settings_repository)
):
    repo.activate_resume(id)


@app.get("/settings/prompts")
def get_all_prompts(
    repo: SettingsRepository = Depends(get_settings_repository),
) -> list[PromptRecord]:
    return repo.get_all_prompts()


@app.post("/settings/prompts")
def add_new_prompt(
    prompt: str = Body(..., min_length=1, embed=True),
    repo: SettingsRepository = Depends(get_settings_repository),
):
    repo.add_prompt(prompt)


@app.patch("/settings/prompts/{id}")
def activate_prompt(
    id: int, repo: SettingsRepository = Depends(get_settings_repository)
):
    repo.activate_prompt(id)


@app.post("/settings/resumes/extract")
def extract_resumes(file: UploadFile = File(...)):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in (".pdf", ".docx"):
        raise HTTPException(status_code=415, detail="Unsupported file type.")
    try:
        if extension == ".pdf":
            text = extract_pdf(file.file)
        else:
            text = extract_docx(file.file)
    except Exception as e:
        logger.error(f"Error {e} when extracting resume text")
        raise HTTPException(status_code=422, detail="Failed to read uploaded document.")

    if not text.strip():
        raise HTTPException(
            status_code=422, detail="No text could be extracted from the document."
        )

    return {"resume_text": text}
