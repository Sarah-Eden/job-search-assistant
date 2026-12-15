import anthropic
from dotenv import load_dotenv
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from job_agent.models import JobRecord, JobSearchParams, ScoreResult
from pathlib import Path
import os, json
import logging
from db.job_repo import JobRepository
from db.settings_repo import SettingsRepository
from db.connection import get_engine

BASE_DIR = Path(__file__).parent.parent
logger = logging.getLogger(__name__)
engine = get_engine()
job_repo = JobRepository(engine)
settings_repo = SettingsRepository(engine)

CLAUDE_MODEL = {"display_name": "Haiku 5.5", "ai_format": "claude-haiku-5-5"}


def format_job_for_prompt(job: JobRecord):
    job_string = f"""Job Title: {job.title} 
Company: {job.company_name} 
Employment Type: {job.employment_type}
Experience Type: {job.experience_level}
Location: {job.location} 
Categories: {job.categories}
Expiry Date: {job.expiry_date}
Description: {job.description}"""

    return job_string


def format_search_params(search_params: list[JobSearchParams]):
    active_params = {}
    for item in search_params:
        if (
            item.param_name
            in (
                "search_terms",
                "seniority",
                "employment_type",
                "country",
                "industry",
            )
            and item.param_value
        ):
            active_params[item.param_name] = item.param_value
    return active_params


def score_job(client, job, candidate_information, prompt) -> ScoreResult | None:

    response = client.messages.parse(
        model=CLAUDE_MODEL["ai_format"],
        max_tokens=1024,
        output_format=ScoreResult,
        system=[
            {
                "type": "text",
                "text": prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(candidate_information),
                        "cache_control": {"type": "ephemeral"},
                    },
                    {"type": "text", "text": job},
                ],
            }
        ],
    )

    return response.parsed_output


def run_job_scorer():
    jobs = job_repo.get_unscored_jobs()
    params = settings_repo.get_all_search_params()
    resume = settings_repo.get_active_resume()
    prompt = settings_repo.get_active_prompt()

    if not resume:
        logger.warning("No resume available for scoring.")
        return
    if not jobs:
        logger.warning("No jobs available for scoring.")
        return

    unscored_jobs = [format_job_for_prompt(job) for job in jobs]
    candidate_information = format_search_params(params)
    candidate_information["resume_content"] = resume.content
    if resume.notes:
        candidate_information["additional_information"] = resume.notes
    prompt_text = prompt.content
    load_dotenv()
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    for job, full_job in zip(unscored_jobs, jobs):
        try:
            score = score_job(client, job, candidate_information, prompt_text)

            if not score:
                logger.error(f"Score failed for {full_job.id}")
                continue
            job_repo.save_score_result(
                job_id=full_job.id,
                resume_id=resume.id,
                prompt_id=prompt.id,
                model=CLAUDE_MODEL["display_name"],
                score_result=score,
            )

        except anthropic.EnforcedSpendLimitReachedError as e:
            logger.error("Spend cap reached:, {e.api_message}")
            break
        except anthropic.APIError as e:
            logger.error(f"Error {e}")
            break
        except (ValidationError, SQLAlchemyError) as e:
            logger.error(f"Error {e} when processing job {full_job.id}.")
