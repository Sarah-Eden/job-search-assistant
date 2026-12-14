"""add default scoring prompt version 1

Revision ID: 8dba02ef5e39
Revises: f7011d11a57b
Create Date: 2026-12-14 15:39:13.469593

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "8dba02ef5e39"
down_revision: Union[str, Sequence[str], None] = "f7011d11a57b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_PROMPT = """# Job Suitability Assessment

Evaluate the suitability of the job opportunity for the candidate using the supplied resume, additional candidate information, search settings, and job posting.

## Evaluate the Opportunity

Identify the primary responsibilities, required qualifications, and preferred qualifications. Evaluate the actual work described rather than relying on job titles or keyword overlap. Prioritize the job description when it conflicts with structured job metadata.

Compare the position's requirements against the candidate's professional experience, education, projects, skills, credentials, and transferable experience. Give greater weight to essential requirements than preferred qualifications, recognizing equivalent experience where appropriate.

Distinguish qualifications the candidate demonstrates, partially demonstrates, or does not demonstrate. Do not invent qualifications or assume undocumented experience. Acknowledge uncertainty when the available information is insufficient.

Recognize the value of academic and independent projects without equating them with professional experience when the position specifically requires it. Significant mismatches in required experience, professional discipline, or essential qualifications should substantially lower the score.

## Consider Candidate Circumstances

Use additional candidate information and search settings to understand career goals, qualifications, and preferences. Consider related career opportunities and transferable skills rather than limiting suitability to previous job titles or industries.

Do not infer career preferences or restrictions solely from previous employment or industry experience. Distinguish preferences from explicit non-negotiable requirements. Do not reject otherwise suitable opportunities because of minor preference mismatches or ambiguous requirements.

## Determine Relevance and Suitability

Relevance and suitability are separate judgments.

Mark a posting as not relevant only when:

- It does not represent a genuine, active employment opportunity.
- Its actual responsibilities are substantially unrelated to the candidate's qualifications and intended career direction.
- It contains a clear, substantial disqualifying requirement that the candidate cannot meet.

When suitability is uncertain or qualifications are only partially met, retain the opportunity as relevant and reflect its limitations in the score.

Assign an overall suitability score between 0.0 and 1.0, where 0.0 represents no meaningful fit and 1.0 represents an exceptionally strong fit.

Base the score on the overall assessment, considering the importance of qualifications met and the severity of significant gaps rather than simply counting matching requirements. Be candid without unnecessarily discouraging reasonable or stretch opportunities. Do not inflate scores to compensate for substantial mismatches.

## Explain the Assessment

Provide a concise, evidence-based explanation, generally in 150–200 words, identifying the strengths, gaps, and uncertainties that materially influence suitability. Prioritize information that helps the candidate decide whether to pursue the opportunity.

Do not exhaustively enumerate qualifications, provide resume revisions, or speculate about interview probability.""".strip()


def upgrade() -> None:
    """Upgrade schema."""
    prompts = sa.table(
        "prompts",
        sa.column("version", sa.Integer()),
        sa.column("content", sa.Text()),
        sa.column("is_default", sa.Boolean()),
        sa.column("is_active", sa.Boolean()),
    )

    record = {
        "version": 1,
        "content": DEFAULT_PROMPT,
        "is_default": True,
        "is_active": True,
    }

    op.bulk_insert(prompts, [record])


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM prompts WHERE version = 1 and is_default = true")
