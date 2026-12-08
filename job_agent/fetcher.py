import logging
from job_agent import himalayas, jobicy
from db.job_repo import JobRepository
from db.settings_repo import SettingsRepository
from db.connection import get_engine

logger = logging.getLogger(__name__)
engine = get_engine()
settings_repo = SettingsRepository(engine)
job_repo = JobRepository(engine)


def process_results(source, results, key):
    for result in results:
        new = 0
        error = 0
        for job in result["jobs"]:
            try:
                std_job = source.standardize_job_result(job)
            except (KeyError, ValueError, TypeError) as e:
                logger.error(
                    f"Error {e} when standardizing {source.__name__.split('.')[-1]} job"
                )
                error += 1
                continue
            outcome = job_repo.process_job_posting(std_job)
            if outcome == "new":
                new += 1
            elif outcome == "error":
                error += 1
        if error > 0 or result["outcome"] != "success":
            final = "partial" if new > 0 else "error"
        else:
            final = "success"
        job_repo.create_search_query(
            query=result["params"][key],
            source=source.__name__.split(".")[-1],
            params=result["params"],
            status=final,
            retrieved_count=len(result["jobs"]),
            provider_total_matches=result["total_jobs"],
            new_jobs=new,
        )


def run_job_search():
    search_terms = settings_repo.get_active_search_params(source="query")
    himalayas_params = settings_repo.get_active_search_params(source="himalayas")
    jobicy_params = settings_repo.get_active_search_params(source="jobicy")

    if not search_terms or not search_terms[0].param_value:
        logger.warning(f"No search terms available.")
        return

    himalayas_terms, himalayas_limit = himalayas.build_search_params(
        terms=search_terms[0], params=himalayas_params
    )
    himalayas_jobs = himalayas.get_jobs(himalayas_terms, himalayas_limit)
    process_results(himalayas, himalayas_jobs, "q")

    jobicy_terms, jobicy_limit = jobicy.build_search_params(
        terms=search_terms[0], params=jobicy_params
    )
    jobicy_jobs = jobicy.get_jobs(jobicy_terms, jobicy_limit)
    process_results(jobicy, jobicy_jobs, "tag")
