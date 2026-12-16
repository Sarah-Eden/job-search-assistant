import itertools
import logging
import httpx
import requests
import time
from db.connection import get_engine
from db.schema import JobApiParams
from db.settings_repo import SettingsRepository
from job_agent.models import JobPosting
from datetime import datetime, timezone
from markdownify import markdownify

logger = logging.getLogger(__name__)


def get_locations():
    locations = {}

    response = requests.get(
        "https://jobicy.com/api/v2/remote-jobs?get=locations", timeout=5
    )
    response.raise_for_status()

    response = response.json()

    for loc in response["locations"]:
        locations[loc["geoName"]] = loc["geoSlug"]

    return locations


def get_industries():
    industries = {}

    response = requests.get(
        "https://jobicy.com/api/v2/remote-jobs?get=industries", timeout=5
    )

    response.raise_for_status()

    response = response.json()

    for i in response["industries"]:
        industries[i["industryName"]] = i["industrySlug"]

    return industries


def update_accepted_values():
    geo_values = get_locations()
    industry_values = get_industries()

    if geo_values and industry_values:
        engine = get_engine()
        repo = SettingsRepository(engine)
        repo.update_accepted_values("jobicy", "geo", geo_values)
        repo.update_accepted_values("jobicy", "industry", industry_values)
    else:
        raise ValueError("Jobicy returned empty taxonomy data")


def build_search_params(terms: JobApiParams, params: list[JobApiParams]):
    params_dict = {"tag": terms.param_value}
    retrieval_limit = None

    for item in params:
        if item.param_name != "retrieval_limit":
            params_dict[item.param_name] = item.param_value
        else:
            retrieval_limit = int(item.param_value[0])

    search_params = [
        dict(zip(params_dict, combo))
        for combo in itertools.product(*params_dict.values())
    ]

    return (search_params, retrieval_limit)


def get_jobs(search_params, max_jobs):
    url = "https://jobicy.com/api/jobs"
    new_jobs = []

    with httpx.Client() as client:
        for terms in search_params:
            jobs = []
            outcome = "success"
            total_jobs = None
            cursor = None

            try:
                while len(jobs) < max_jobs:
                    params = {**terms, "count": (min(100, max_jobs - len(jobs)))}

                    if cursor is not None:
                        params["cursor"] = cursor

                    time.sleep(1)
                    response = client.get(url, params=params, timeout=15)
                    response.raise_for_status()
                    data = response.json()

                    if data["jobs"] == []:
                        break

                    jobs.extend(data["jobs"])

                    cursor = data.get("nextCursor")

                    if cursor is None:
                        break

            except httpx.RequestError as e:
                logger.error(
                    f"Request error {e} occured while requesting {e.request.url}"
                )
                outcome = "partial" if jobs else "error"
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Error response {e.response.status_code} requesting jobs from {e.request.url}"
                )
                outcome = "partial" if jobs else "error"

            new_jobs.append(
                {
                    "jobs": jobs[:max_jobs],
                    "params": terms,
                    "outcome": outcome,
                    "total_jobs": total_jobs,
                }
            )

    return new_jobs


def standardize_job_result(job: dict) -> JobPosting:

    job_description = markdownify(job["jobDescription"], heading_style="ATX")
    pub_date = datetime.fromisoformat(job["pubDate"]).date()
    expiry_date = (
        datetime.fromisoformat(job.get("expiryDate")).date()
        if job.get("expiryDate")
        else None
    )

    new_job = JobPosting(
        title=job["jobTitle"],
        source="jobicy",
        source_job_id=str(job["id"]),
        description=job_description,
        company_name=job["companyName"],
        employment_type=", ".join(job["jobType"]),
        experience_level=[job["jobLevel"]],
        location=[job["jobGeo"]],
        categories=job["jobIndustry"],
        pub_date=pub_date,
        expiry_date=expiry_date,
        application_url=job["url"],
    )

    return new_job
