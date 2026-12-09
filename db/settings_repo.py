from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session
from db.schema import JobApiParams, Resume, Prompt
import logging

from job_agent.models import JobSearchParamsUpdate

logger = logging.getLogger(__name__)


class SettingsRepository:
    def __init__(self, engine):
        self.engine = engine

    def get_all_search_params(self):
        with Session(self.engine) as session:
            stmt = select(JobApiParams)
            return list(session.scalars(stmt))

    def get_active_search_params(self, source):
        with Session(self.engine) as session:
            stmt = select(JobApiParams).where(JobApiParams.source == source)
            records = list(session.scalars(stmt))
            return [record for record in records if record.param_value]

    def update_search_params(self, source, params_update: JobSearchParamsUpdate):
        with Session(self.engine) as session:
            stmt = select(JobApiParams).where(JobApiParams.source == source)
            app = list(session.scalars(stmt))
            records = {record.param_name: record for record in app}

            for field in params_update.model_dump():
                if field not in records:
                    raise ValueError(f"Row not found for {source}, {field}")

            for field, value in params_update.model_dump().items():
                records[field].param_value = value

            session.commit()

    def update_accepted_values(self, source, param_name, accepted_values):
        with Session(self.engine) as session:
            stmt = select(JobApiParams).where(
                JobApiParams.source == source, JobApiParams.param_name == param_name
            )
            app = session.scalars(stmt).one()
            app.accepted_values = accepted_values
            session.commit()

    def add_resume(self, content: str, notes: str | None):
        with Session(self.engine) as session:
            active_resume = session.scalars(
                select(Resume).where(Resume.is_active == True)
            ).one_or_none()
            if active_resume:
                active_resume.is_active = False
                session.flush()

            stmt = select(Resume).order_by(Resume.version.desc()).limit(1)
            last_version = session.scalars(stmt).one_or_none()
            if last_version is None:
                new_version = 1
            else:
                new_version = last_version.version + 1

            new_resume = Resume(
                version=new_version, content=content, notes=notes, is_active=True
            )
            session.add(new_resume)
            session.commit()

    def get_resume(self, id: int):
        with Session(self.engine) as session:
            stmt = select(Resume).where(Resume.id == id)
            return session.scalars(stmt).one()

    def get_active_resume(self):
        with Session(self.engine) as session:
            stmt = select(Resume).where(Resume.is_active == True)
            return session.scalars(stmt).one_or_none()

    def get_all_resumes(self):
        with Session(self.engine) as session:
            stmt = select(Resume).order_by(Resume.version.desc())
            return list(session.scalars(stmt))

    def activate_resume(self, id):
        with Session(self.engine) as session:
            active_resume = session.scalars(
                select(Resume).where(Resume.is_active == True)
            ).one_or_none()
            if active_resume:
                active_resume.is_active = False
                session.flush()

            stmt = select(Resume).where(Resume.id == id)
            resume = session.scalars(stmt).one()
            resume.is_active = True
            session.commit()

    def add_prompt(self, prompt: str):
        with Session(self.engine) as session:
            active_prompt = session.scalars(
                select(Prompt).where(Prompt.is_active == True)
            ).one()
            active_prompt.is_active = False
            session.flush()

            stmt = (
                select(Prompt)
                .where(Prompt.is_default == False)
                .order_by(Prompt.version.desc())
                .limit(1)
            )
            record = session.scalars(stmt).one_or_none()
            if record:
                new_version = record.version + 1
            else:
                new_version = 1

            new_prompt = Prompt(
                version=new_version, content=prompt, is_default=False, is_active=True
            )
            session.add(new_prompt)
            session.commit()

    def get_prompt(self, id):
        with Session(self.engine) as session:
            stmt = select(Prompt).where(Prompt.id == id)
            return session.scalars(stmt).one()

    def get_active_prompt(self):
        with Session(self.engine) as session:
            stmt = select(Prompt).where(Prompt.is_active == True)
            return session.scalars(stmt).one()

    def get_all_prompts(self):
        with Session(self.engine) as session:
            stmt = select(Prompt).order_by(Prompt.is_default, Prompt.version.desc())
            return list(session.scalars(stmt))

    def activate_prompt(self, id):
        with Session(self.engine) as session:
            active_prompt = session.scalars(
                select(Prompt).where(Prompt.is_active == True)
            ).one_or_none()
            if active_prompt:
                active_prompt.is_active = False
                session.flush()

            stmt = select(Prompt).where(Prompt.id == id)
            prompt = session.scalars(stmt).one()
            prompt.is_active = True
            session.commit()

    def restore_default_prompt(self):
        with Session(self.engine) as session:
            active_prompt = session.scalars(
                select(Prompt).where(Prompt.is_active == True)
            ).one()
            active_prompt.is_active = False
            session.flush()

            stmt = (
                select(Prompt)
                .where(Prompt.is_default == True)
                .order_by(Prompt.version.desc())
                .limit(1)
            )
            prompt = session.scalars(stmt).one()
            prompt.is_active = True
            session.commit()
