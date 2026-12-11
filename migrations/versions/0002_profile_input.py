"""The input of an LLM profile: `pdf` (the AI summary, as before) or `metadata` (title, keywords and abstracts only)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11 05:10:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0002'
down_revision: str | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('paper_profile', sa.Column('input', sa.Text(), server_default='pdf', nullable=False),
                  schema='work')
    op.create_check_constraint(op.f('ck_paper_profile_input'), 'paper_profile', "input IN ('pdf', 'metadata')",
                               schema='work')
    op.drop_constraint(op.f('pk_paper_profile'), 'paper_profile', type_='primary', schema='work')
    op.create_primary_key(op.f('pk_paper_profile'), 'paper_profile', ['paper_id', 'input'], schema='work')


def downgrade() -> None:
    op.execute("DELETE FROM work.paper_profile WHERE input <> 'pdf'")
    op.drop_constraint(op.f('pk_paper_profile'), 'paper_profile', type_='primary', schema='work')
    op.create_primary_key(op.f('pk_paper_profile'), 'paper_profile', ['paper_id'], schema='work')
    op.drop_constraint(op.f('ck_paper_profile_input'), 'paper_profile', type_='check', schema='work')
    op.drop_column('paper_profile', 'input', schema='work')
