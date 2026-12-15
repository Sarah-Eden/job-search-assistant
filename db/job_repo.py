from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from db.schema import (
    Job,
    Score,
    Application,
    SearchQuery,
)
from job_agent.models import JobPosting, JobRecord, ApplicationUpdate, ScoreResult
from datetime import datetime, date, time
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class JobRepository:
    def __init__(self, engine):
        self.engine = engine

    def create_search_query(
        self,
        query: str,
        source: str,
        params: dict,
        status: str,
        retrieved_count: int,
        provider_total_matches: int | None,
        new_jobs: int,
    ):
        with Session(self.engine) as session:
            search_query = SearchQuery(
                query_text=query,
                source=source,
                parameters=params,
                status=status,
                retrieved_count=retrieved_count,
                provider_total_matches=provider_total_matches,
                new_jobs=new_jobs,
            )
            session.add(search_query)
            session.commit()

    def process_job_posting(self, job: JobPosting):
        with Session(self.engine) as session:
            try:
                stmt = insert(Job).values(job.model_dump())
                stmt = stmt.on_conflict_do_nothing(
                    index_elements=["source", "source_job_id"]
                )
                stmt = stmt.returning(Job.id)
                result = session.execute(stmt)
                job_id = result.scalar_one_or_none()
                session.commit()

                if job_id is None:
                    return "duplicate"
                return "new"
            except IntegrityError as e:
                session.rollback()
                logger.error(
                    f"Unexpected integrity error {e} for {job.application_url}"
                )
                return "error"

    def get_unscored_jobs(self):
        with Session(self.engine) as session:
            stmt = select(Job).where(
                ~Job.score.has(),
                or_(Job.expiry_date >= date.today(), Job.expiry_date.is_(None)),
            )
            return [JobRecord.model_validate(job) for job in session.scalars(stmt)]

    def save_score_result(
        self,
        job_id: int,
        resume_id: int,
        prompt_id: int,
        model: str,
        score_result: ScoreResult,
    ):
        with Session(self.engine) as session:
            job_record = session.scalars(select(Job).where(Job.id == job_id)).one()
            job_record.is_relevant = score_result.is_relevant

            if not score_result.is_relevant and job_record.review_status == "new":
                job_record.review_status = "declined"

            new_score = Score(
                job_id=job_id,
                resume_id=resume_id,
                prompt_id=prompt_id,
                model=model,
                score=score_result.score,
                score_details=score_result.score_details,
            )
            session.add(new_score)
            session.commit()

    def get_jobs(
        self,
        is_relevant: Optional[bool],
        review_status: Optional[str],
        date_type: Optional[str],
        start_date: Optional[date],
        end_date: Optional[date],
    ):
        with Session(self.engine) as session:
            terms = []
            if is_relevant is not None:
                terms.append(Job.is_relevant == is_relevant)
            if review_status is not None:
                terms.append(Job.review_status == review_status)
            if date_type is not None:
                col = getattr(Job, date_type)
                if start_date is not None:
                    start = (
                        datetime.combine(start_date, time.min)
                        if date_type == "created_at"
                        else start_date
                    )
                    terms.append(col >= start)
                if end_date is not None:
                    end = (
                        datetime.combine(end_date, time(23, 59))
                        if date_type == "created_at"
                        else end_date
                    )
                    terms.append(col <= end)
            stmt = select(Job).where(*terms)
            return list(session.scalars(stmt))

    def update_job_status(self, id, review_status):
        with Session(self.engine) as session:
            record = session.scalars(select(Job).where(Job.id == id)).one()
            record.review_status = review_status
            session.commit()

    def get_job_details(self, id):
        with Session(self.engine) as session:
            job = session.scalars(select(Job).where(Job.id == id)).one()
            score = job.score
            application = job.application
            return job, score, application

    def create_application(self, id):
        with Session(self.engine) as session:
            app_record = session.scalars(
                select(Application).where(Application.job_id == id)
            ).first()

            if app_record is None:
                app = Application(job_id=id)
                session.add(app)
                session.commit()

    def update_application(
        self, application_update: ApplicationUpdate, application_id: int
    ):
        with Session(self.engine) as session:
            app = session.scalars(
                select(Application).where(Application.id == application_id)
            ).one()
            for field, value in application_update.model_dump(
                exclude_unset=True
            ).items():
                setattr(app, field, value)
            session.commit()
