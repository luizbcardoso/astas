"""Initial schema: the `work` and `pub` schemas, with the vector and unaccent extensions

Revision ID: 0001
Revises:
Create Date: 2026-12-10 20:01:18.813596
"""
from collections.abc import Sequence

import pgvector.sqlalchemy.vector
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.execute("CREATE SCHEMA work")
    op.execute("CREATE SCHEMA pub")
    op.create_table('app_user',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.Text(), nullable=False),
    sa.Column('password_hash', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_app_user')),
    sa.UniqueConstraint('email', name=op.f('uq_app_user_email')),
    schema='work'
    )
    op.create_table('cache',
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_cache')),
    schema='work'
    )
    op.create_index(op.f('ix_cache_kind'), 'cache', ['kind'], unique=False, schema='work')
    op.create_table('oai_record',
    sa.Column('identifier', sa.Text(), nullable=False),
    sa.Column('datestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('set_spec', sa.Text(), nullable=True),
    sa.Column('xml', sa.Text(), nullable=False),
    sa.Column('sha256', sa.Text(), nullable=False),
    sa.Column('deleted', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('harvested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('identifier', name=op.f('pk_oai_record')),
    schema='work'
    )
    op.create_table('openalex_topic',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('level', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('parent_id', sa.Text(), nullable=True),
    sa.CheckConstraint("level IN ('domain', 'field', 'subfield', 'topic')", name=op.f('ck_openalex_topic_level')),
    sa.ForeignKeyConstraint(['parent_id'], ['work.openalex_topic.id'], name=op.f('fk_openalex_topic_parent_id_openalex_topic'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_openalex_topic')),
    schema='work'
    )
    op.create_index(op.f('ix_openalex_topic_parent_id'), 'openalex_topic', ['parent_id'], unique=False, schema='work')
    op.create_table('openalex_vector',
    sa.Column('openalex_work_id', sa.Text(), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('vector', pgvector.sqlalchemy.vector.VECTOR(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('openalex_work_id', 'model', name=op.f('pk_openalex_vector')),
    schema='work'
    )
    op.create_table('program',
    sa.Column('survey_url', sa.Text(), nullable=True),
    sa.Column('process_enabled', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('publish_enabled', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('collection', sa.Text(), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('acronym', sa.Text(), nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('former_names', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('description', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('founded_on', sa.Date(), nullable=True),
    sa.Column('logo', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('is_validated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_program')),
    sa.UniqueConstraint('collection', name=op.f('uq_program_collection')),
    sa.UniqueConstraint('slug', name=op.f('uq_program_slug')),
    schema='work'
    )
    op.create_table('researcher',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('aliases', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_researcher')),
    schema='work'
    )
    op.create_table('sdg',
    sa.Column('id', sa.SmallInteger(), autoincrement=False, nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('short', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('color', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sdg')),
    schema='work'
    )
    op.create_table('setting',
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_setting')),
    schema='work'
    )
    op.create_table('audit_event',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('target', sa.Text(), nullable=True),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['work.app_user.id'], name=op.f('fk_audit_event_user_id_app_user'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_event')),
    schema='work'
    )
    op.create_index(op.f('ix_audit_event_user_id'), 'audit_event', ['user_id'], unique=False, schema='work')
    op.create_table('job',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=True),
    sa.Column('params', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('status', sa.Text(), server_default='queued', nullable=False),
    sa.Column('progress', sa.Float(), server_default=sa.text('0'), nullable=False),
    sa.Column('log', sa.Text(), server_default='', nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('worker', sa.Text(), nullable=True),
    sa.Column('cancel_requested', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status IN ('queued', 'running', 'done', 'failed', 'cancelled')", name=op.f('ck_job_status')),
    sa.ForeignKeyConstraint(['program_id'], ['work.program.id'], name=op.f('fk_job_program_id_program'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job')),
    schema='work'
    )
    op.create_index(op.f('ix_job_program_id'), 'job', ['program_id'], unique=False, schema='work')
    op.create_index('ix_job_queued', 'job', ['id'], unique=False, schema='work', postgresql_where=sa.text("status = 'queued'"))
    op.create_index('uq_job_one_running', 'job', ['status'], unique=True, schema='work', postgresql_where=sa.text("status = 'running'"))
    op.create_table('login_attempt',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('failures', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('last_failure_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['work.app_user.id'], name=op.f('fk_login_attempt_user_id_app_user'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_login_attempt')),
    schema='work'
    )
    op.create_table('model_run',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.Column('params', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('status', sa.Text(), server_default='queued', nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['program_id'], ['work.program.id'], name=op.f('fk_model_run_program_id_program'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_model_run')),
    schema='work'
    )
    op.create_index(op.f('ix_model_run_program_id'), 'model_run', ['program_id'], unique=False, schema='work')
    op.create_table('openalex_trend',
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('scope', sa.Text(), nullable=False),
    sa.Column('count', sa.Integer(), nullable=False),
    sa.Column('share', sa.Float(), nullable=False),
    sa.Column('openalex_topic_id', sa.Text(), nullable=False),
    sa.CheckConstraint("scope IN ('world', 'brazil')", name=op.f('ck_openalex_trend_scope')),
    sa.ForeignKeyConstraint(['openalex_topic_id'], ['work.openalex_topic.id'], name=op.f('fk_openalex_trend_openalex_topic_id_openalex_topic'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('year', 'scope', 'openalex_topic_id', name=op.f('pk_openalex_trend')),
    schema='work'
    )
    op.create_table('paper',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('handle', sa.Text(), nullable=False),
    sa.Column('oai_identifier', sa.Text(), nullable=False),
    sa.Column('degree', sa.Text(), nullable=True),
    sa.Column('year', sa.Integer(), nullable=True),
    sa.Column('year_source', sa.Text(), nullable=True),
    sa.Column('language', sa.Text(), nullable=True),
    sa.Column('text_status', sa.Text(), nullable=True),
    sa.Column('defended_on', sa.Date(), nullable=True),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('title_en', sa.Text(), nullable=True),
    sa.Column('abstract_pt', sa.Text(), nullable=True),
    sa.Column('abstract_en', sa.Text(), nullable=True),
    sa.Column('keywords_pt', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('keywords_en', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('committee', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('access_rights', sa.Text(), nullable=True),
    sa.Column('embargo_until', sa.Date(), nullable=True),
    sa.Column('funding', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('research_line', sa.Text(), nullable=True),
    sa.Column('program_name', sa.Text(), nullable=True),
    sa.Column('merged_handles', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('provenance', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("degree IN ('master', 'doctorate')", name=op.f('ck_paper_degree')),
    sa.CheckConstraint("text_status IN ('full', 'partial_only', 'none')", name=op.f('ck_paper_text_status')),
    sa.CheckConstraint("year_source IN ('metadata', 'duplicate', 'cover')", name=op.f('ck_paper_year_source')),
    sa.ForeignKeyConstraint(['program_id'], ['work.program.id'], name=op.f('fk_paper_program_id_program'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_paper')),
    sa.UniqueConstraint('handle', name=op.f('uq_paper_handle')),
    sa.UniqueConstraint('oai_identifier', name=op.f('uq_paper_oai_identifier')),
    schema='work'
    )
    op.create_index(op.f('ix_paper_program_id'), 'paper', ['program_id'], unique=False, schema='work')
    op.create_table('research_line',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('first_year', sa.Integer(), nullable=True),
    sa.Column('last_year', sa.Integer(), nullable=True),
    sa.Column('works', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.ForeignKeyConstraint(['program_id'], ['work.program.id'], name=op.f('fk_research_line_program_id_program'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_research_line')),
    sa.UniqueConstraint('program_id', 'name', name=op.f('uq_research_line_program_id_name')),
    schema='work'
    )
    op.create_index(op.f('ix_research_line_program_id'), 'research_line', ['program_id'], unique=False, schema='work')
    op.create_table('user_session',
    sa.Column('token_hash', sa.LargeBinary(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['work.app_user.id'], name=op.f('fk_user_session_user_id_app_user'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash', name=op.f('pk_user_session')),
    schema='work'
    )
    op.create_index(op.f('ix_user_session_user_id'), 'user_session', ['user_id'], unique=False, schema='work')
    op.create_table('authorship',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('position', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('researcher_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("role IN ('author', 'advisor', 'co_advisor')", name=op.f('ck_authorship_role')),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_authorship_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['researcher_id'], ['work.researcher.id'], name=op.f('fk_authorship_researcher_id_researcher'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_authorship')),
    sa.UniqueConstraint('paper_id', 'researcher_id', 'role', name=op.f('uq_authorship_paper_id_researcher_id_role')),
    schema='work'
    )
    op.create_index(op.f('ix_authorship_paper_id'), 'authorship', ['paper_id'], unique=False, schema='work')
    op.create_index(op.f('ix_authorship_researcher_id'), 'authorship', ['researcher_id'], unique=False, schema='work')
    op.create_table('embedding',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('input', sa.Text(), nullable=False),
    sa.Column('vector', pgvector.sqlalchemy.vector.VECTOR(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_embedding_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_embedding')),
    sa.UniqueConstraint('paper_id', 'model', 'input', name=op.f('uq_embedding_paper_id_model_input')),
    schema='work'
    )
    op.execute("CREATE INDEX embedding_bge_m3_hnsw ON work.embedding "
               "USING hnsw ((vector::vector(1024)) vector_cosine_ops) WHERE model = 'bge-m3'")
    op.create_index(op.f('ix_embedding_paper_id'), 'embedding', ['paper_id'], unique=False, schema='work')
    op.create_table('facet',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('evidence', sa.Text(), nullable=True),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("kind IN ('nanosystem', 'application', 'methods')", name=op.f('ck_facet_kind')),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_facet_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_facet_run_id_model_run'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_facet')),
    schema='work'
    )
    op.create_index(op.f('ix_facet_paper_id'), 'facet', ['paper_id'], unique=False, schema='work')
    op.create_index(op.f('ix_facet_run_id'), 'facet', ['run_id'], unique=False, schema='work')
    op.create_table('paper_file',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('original_name', sa.Text(), nullable=False),
    sa.Column('bundle', sa.Text(), server_default='ORIGINAL', nullable=False),
    sa.Column('path', sa.Text(), nullable=True),
    sa.Column('md5', sa.Text(), nullable=True),
    sa.Column('sha256', sa.Text(), nullable=True),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('name_signal', sa.Text(), nullable=False),
    sa.Column('access_status', sa.Text(), nullable=False),
    sa.Column('page_count', sa.Integer(), nullable=True),
    sa.Column('page_sources', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('is_chosen', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('choice_reason', sa.Text(), nullable=True),
    sa.Column('needs_review', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.CheckConstraint("access_status IN ('on_disk', 'embargoed', 'missing')", name=op.f('ck_paper_file_access_status')),
    sa.CheckConstraint("name_signal IN ('partial', 'full', 'neutral')", name=op.f('ck_paper_file_name_signal')),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_file_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_paper_file')),
    schema='work'
    )
    op.create_index(op.f('ix_paper_file_paper_id'), 'paper_file', ['paper_id'], unique=False, schema='work')
    op.create_table('paper_line',
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('line_id', sa.Integer(), nullable=True),
    sa.Column('score', sa.Double(), nullable=True),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("source IN ('capes', 'llm')", name=op.f('ck_paper_line_source')),
    sa.ForeignKeyConstraint(['line_id'], ['work.research_line.id'], name=op.f('fk_paper_line_line_id_research_line'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_line_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('paper_id', 'source', name=op.f('pk_paper_line')),
    schema='work'
    )
    op.create_index(op.f('ix_paper_line_line_id'), 'paper_line', ['line_id'], unique=False, schema='work')
    op.create_table('paper_openalex_topic',
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('openalex_topic_id', sa.Text(), nullable=False),
    sa.CheckConstraint("source IN ('local', 'api')", name=op.f('ck_paper_openalex_topic_source')),
    sa.CheckConstraint('rank BETWEEN 1 AND 3', name=op.f('ck_paper_openalex_topic_rank')),
    sa.ForeignKeyConstraint(['openalex_topic_id'], ['work.openalex_topic.id'], name=op.f('fk_paper_openalex_topic_openalex_topic_id_openalex_topic'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_openalex_topic_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('rank', 'paper_id', name=op.f('pk_paper_openalex_topic')),
    schema='work'
    )
    op.create_index(op.f('ix_paper_openalex_topic_openalex_topic_id'), 'paper_openalex_topic', ['openalex_topic_id'], unique=False, schema='work')
    op.create_table('paper_profile',
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('profile', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('evidence', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_profile_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('paper_id', name=op.f('pk_paper_profile')),
    schema='work'
    )
    op.create_table('paper_projection',
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_projection_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_paper_projection_run_id_model_run'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('run_id', 'paper_id', name=op.f('pk_paper_projection')),
    schema='work'
    )
    op.create_table('paper_sdg',
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('sdg_id', sa.SmallInteger(), nullable=False),
    sa.CheckConstraint("source IN ('local', 'api')", name=op.f('ck_paper_sdg_source')),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_sdg_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sdg_id'], ['work.sdg.id'], name=op.f('fk_paper_sdg_sdg_id_sdg'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('paper_id', 'sdg_id', name=op.f('pk_paper_sdg')),
    schema='work'
    )
    op.create_table('related_work',
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('similarity', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('related_paper_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_related_work_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['related_paper_id'], ['work.paper.id'], name=op.f('fk_related_work_related_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_related_work_run_id_model_run'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('rank', 'run_id', 'paper_id', name=op.f('pk_related_work')),
    schema='work'
    )
    op.create_index(op.f('ix_related_work_related_paper_id'), 'related_work', ['related_paper_id'], unique=False, schema='work')
    op.create_table('review_item',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=True),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('status', sa.Text(), server_default='open', nullable=False),
    sa.Column('resolution', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status IN ('open', 'resolved', 'dismissed')", name=op.f('ck_review_item_status')),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_review_item_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_review_item')),
    schema='work'
    )
    op.create_index(op.f('ix_review_item_paper_id'), 'review_item', ['paper_id'], unique=False, schema='work')
    op.create_table('snapshot',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('status', sa.Text(), server_default='draft', nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('frozen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('manifest', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name=op.f('ck_snapshot_status')),
    sa.ForeignKeyConstraint(['program_id'], ['work.program.id'], name=op.f('fk_snapshot_program_id_program'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_snapshot_run_id_model_run'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_snapshot')),
    sa.UniqueConstraint('program_id', 'version', name=op.f('uq_snapshot_program_id_version')),
    schema='work'
    )
    op.create_index(op.f('ix_snapshot_program_id'), 'snapshot', ['program_id'], unique=False, schema='work')
    op.create_index(op.f('ix_snapshot_run_id'), 'snapshot', ['run_id'], unique=False, schema='work')
    op.create_table('topic',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('label', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('terms', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_topic_run_id_model_run'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_topic')),
    sa.UniqueConstraint('run_id', 'code', name=op.f('uq_topic_run_id_code')),
    schema='work'
    )
    op.create_index(op.f('ix_topic_run_id'), 'topic', ['run_id'], unique=False, schema='work')
    op.create_table('literature_item',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('openalex_work_id', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('year', sa.Integer(), nullable=True),
    sa.Column('doi', sa.Text(), nullable=True),
    sa.Column('venue', sa.Text(), nullable=True),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('reason', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=True),
    sa.Column('paper_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_literature_item_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_literature_item_run_id_model_run'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['topic_id'], ['work.topic.id'], name=op.f('fk_literature_item_topic_id_topic'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_literature_item')),
    schema='work'
    )
    op.create_index(op.f('ix_literature_item_paper_id'), 'literature_item', ['paper_id'], unique=False, schema='work')
    op.create_index(op.f('ix_literature_item_run_id'), 'literature_item', ['run_id'], unique=False, schema='work')
    op.create_index(op.f('ix_literature_item_topic_id'), 'literature_item', ['topic_id'], unique=False, schema='work')
    op.create_table('metric',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('value', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['run_id'], ['work.model_run.id'], name=op.f('fk_metric_run_id_model_run'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['topic_id'], ['work.topic.id'], name=op.f('fk_metric_topic_id_topic'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_metric')),
    schema='work'
    )
    op.create_index(op.f('ix_metric_run_id'), 'metric', ['run_id'], unique=False, schema='work')
    op.create_index(op.f('ix_metric_topic_id'), 'metric', ['topic_id'], unique=False, schema='work')
    op.create_table('paper_section',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=True),
    sa.Column('first_page', sa.Integer(), nullable=True),
    sa.Column('last_page', sa.Integer(), nullable=True),
    sa.Column('method', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('char_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('tokens', sa.Integer(), nullable=True),
    sa.Column('text', sa.Text(), nullable=True),
    sa.CheckConstraint("kind IN ('resumo', 'abstract', 'introduction', 'objectives', 'methods', 'results', 'articles', 'conclusion', 'references')", name=op.f('ck_paper_section_kind')),
    sa.CheckConstraint("method IN ('outline', 'toc', 'pattern', 'front')", name=op.f('ck_paper_section_method')),
    sa.CheckConstraint("status IN ('found', 'omitted', 'out_of_range')", name=op.f('ck_paper_section_status')),
    sa.ForeignKeyConstraint(['file_id'], ['work.paper_file.id'], name=op.f('fk_paper_section_file_id_paper_file'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_section_paper_id_paper'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_paper_section')),
    sa.UniqueConstraint('file_id', 'kind', name=op.f('uq_paper_section_file_id_kind')),
    schema='work'
    )
    op.create_index(op.f('ix_paper_section_file_id'), 'paper_section', ['file_id'], unique=False, schema='work')
    op.create_index(op.f('ix_paper_section_paper_id'), 'paper_section', ['paper_id'], unique=False, schema='work')
    op.create_table('paper_topic',
    sa.Column('weight', sa.Float(), nullable=False),
    sa.Column('is_primary', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['work.paper.id'], name=op.f('fk_paper_topic_paper_id_paper'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['topic_id'], ['work.topic.id'], name=op.f('fk_paper_topic_topic_id_topic'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('paper_id', 'topic_id', name=op.f('pk_paper_topic')),
    schema='work'
    )
    op.create_table('authorship',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('position', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('researcher_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("role IN ('author', 'advisor', 'co_advisor')", name=op.f('ck_authorship_role')),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_authorship')),
    sa.UniqueConstraint('snapshot_id', 'paper_id', 'researcher_id', 'role', name=op.f('uq_authorship_snapshot_id_paper_id_researcher_id_role')),
    schema='pub'
    )
    op.create_index(op.f('ix_authorship_paper_id'), 'authorship', ['paper_id'], unique=False, schema='pub')
    op.create_index(op.f('ix_authorship_researcher_id'), 'authorship', ['researcher_id'], unique=False, schema='pub')
    op.create_table('facet',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('evidence', sa.Text(), nullable=True),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("kind IN ('nanosystem', 'application', 'methods')", name=op.f('ck_facet_kind')),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_facet')),
    schema='pub'
    )
    op.create_index(op.f('ix_facet_paper_id'), 'facet', ['paper_id'], unique=False, schema='pub')
    op.create_index(op.f('ix_facet_run_id'), 'facet', ['run_id'], unique=False, schema='pub')
    op.create_table('literature_item',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('openalex_work_id', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('year', sa.Integer(), nullable=True),
    sa.Column('doi', sa.Text(), nullable=True),
    sa.Column('venue', sa.Text(), nullable=True),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('reason', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=True),
    sa.Column('paper_id', sa.Integer(), nullable=True),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_literature_item')),
    schema='pub'
    )
    op.create_index(op.f('ix_literature_item_paper_id'), 'literature_item', ['paper_id'], unique=False, schema='pub')
    op.create_index(op.f('ix_literature_item_run_id'), 'literature_item', ['run_id'], unique=False, schema='pub')
    op.create_index(op.f('ix_literature_item_topic_id'), 'literature_item', ['topic_id'], unique=False, schema='pub')
    op.create_table('metric',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('value', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=True),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_metric')),
    schema='pub'
    )
    op.create_index(op.f('ix_metric_run_id'), 'metric', ['run_id'], unique=False, schema='pub')
    op.create_index(op.f('ix_metric_topic_id'), 'metric', ['topic_id'], unique=False, schema='pub')
    op.create_table('openalex_topic',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('level', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('parent_id', sa.Text(), nullable=True),
    sa.CheckConstraint("level IN ('domain', 'field', 'subfield', 'topic')", name=op.f('ck_openalex_topic_level')),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_openalex_topic')),
    schema='pub'
    )
    op.create_index(op.f('ix_openalex_topic_parent_id'), 'openalex_topic', ['parent_id'], unique=False, schema='pub')
    op.create_table('openalex_trend',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('scope', sa.Text(), nullable=False),
    sa.Column('count', sa.Integer(), nullable=False),
    sa.Column('share', sa.Float(), nullable=False),
    sa.Column('openalex_topic_id', sa.Text(), nullable=False),
    sa.CheckConstraint("scope IN ('world', 'brazil')", name=op.f('ck_openalex_trend_scope')),
    sa.PrimaryKeyConstraint('snapshot_id', 'year', 'scope', 'openalex_topic_id', name=op.f('pk_openalex_trend')),
    schema='pub'
    )
    op.create_table('paper',
    sa.Column('pdf_url', sa.Text(), nullable=True),
    sa.Column('title_display', sa.Text(), nullable=True),
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('handle', sa.Text(), nullable=False),
    sa.Column('oai_identifier', sa.Text(), nullable=False),
    sa.Column('degree', sa.Text(), nullable=True),
    sa.Column('year', sa.Integer(), nullable=True),
    sa.Column('year_source', sa.Text(), nullable=True),
    sa.Column('language', sa.Text(), nullable=True),
    sa.Column('text_status', sa.Text(), nullable=True),
    sa.Column('defended_on', sa.Date(), nullable=True),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('title_en', sa.Text(), nullable=True),
    sa.Column('abstract_pt', sa.Text(), nullable=True),
    sa.Column('abstract_en', sa.Text(), nullable=True),
    sa.Column('keywords_pt', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('keywords_en', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('committee', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('access_rights', sa.Text(), nullable=True),
    sa.Column('embargo_until', sa.Date(), nullable=True),
    sa.Column('funding', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('research_line', sa.Text(), nullable=True),
    sa.Column('program_name', sa.Text(), nullable=True),
    sa.Column('merged_handles', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('provenance', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("degree IN ('master', 'doctorate')", name=op.f('ck_paper_degree')),
    sa.CheckConstraint("text_status IN ('full', 'partial_only', 'none')", name=op.f('ck_paper_text_status')),
    sa.CheckConstraint("year_source IN ('metadata', 'duplicate', 'cover')", name=op.f('ck_paper_year_source')),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_paper')),
    sa.UniqueConstraint('snapshot_id', 'handle', name=op.f('uq_paper_snapshot_id_handle')),
    sa.UniqueConstraint('snapshot_id', 'oai_identifier', name=op.f('uq_paper_snapshot_id_oai_identifier')),
    schema='pub'
    )
    op.create_index(op.f('ix_paper_program_id'), 'paper', ['program_id'], unique=False, schema='pub')
    op.create_table('paper_line',
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('line_id', sa.Integer(), nullable=True),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.CheckConstraint("source IN ('capes', 'llm')", name=op.f('ck_paper_line_source')),
    sa.PrimaryKeyConstraint('paper_id', 'snapshot_id', name=op.f('pk_paper_line')),
    schema='pub'
    )
    op.create_index(op.f('ix_paper_line_line_id'), 'paper_line', ['line_id'], unique=False, schema='pub')
    op.create_table('paper_openalex_topic',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('openalex_topic_id', sa.Text(), nullable=False),
    sa.CheckConstraint("source IN ('local', 'api')", name=op.f('ck_paper_openalex_topic_source')),
    sa.CheckConstraint('rank BETWEEN 1 AND 3', name=op.f('ck_paper_openalex_topic_rank')),
    sa.PrimaryKeyConstraint('snapshot_id', 'rank', 'paper_id', name=op.f('pk_paper_openalex_topic')),
    schema='pub'
    )
    op.create_index(op.f('ix_paper_openalex_topic_openalex_topic_id'), 'paper_openalex_topic', ['openalex_topic_id'], unique=False, schema='pub')
    op.create_table('paper_projection',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'run_id', 'paper_id', name=op.f('pk_paper_projection')),
    schema='pub'
    )
    op.create_table('paper_sdg',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('sdg_id', sa.SmallInteger(), nullable=False),
    sa.CheckConstraint("source IN ('local', 'api')", name=op.f('ck_paper_sdg_source')),
    sa.PrimaryKeyConstraint('snapshot_id', 'paper_id', 'sdg_id', name=op.f('pk_paper_sdg')),
    schema='pub'
    )
    op.create_table('paper_topic',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('weight', sa.Float(), nullable=False),
    sa.Column('is_primary', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('topic_id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'paper_id', 'topic_id', name=op.f('pk_paper_topic')),
    schema='pub'
    )
    op.create_table('program',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('collection', sa.Text(), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('acronym', sa.Text(), nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('former_names', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('description', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('founded_on', sa.Date(), nullable=True),
    sa.Column('logo', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('is_validated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_program')),
    sa.UniqueConstraint('snapshot_id', 'collection', name=op.f('uq_program_snapshot_id_collection')),
    sa.UniqueConstraint('snapshot_id', 'slug', name=op.f('uq_program_snapshot_id_slug')),
    schema='pub'
    )
    op.create_table('related_work',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('rank', sa.SmallInteger(), nullable=False),
    sa.Column('similarity', sa.Float(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('related_paper_id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'rank', 'run_id', 'paper_id', name=op.f('pk_related_work')),
    schema='pub'
    )
    op.create_index(op.f('ix_related_work_related_paper_id'), 'related_work', ['related_paper_id'], unique=False, schema='pub')
    op.create_table('research_line',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.Column('label', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id', 'snapshot_id', name=op.f('pk_research_line')),
    schema='pub'
    )
    op.create_index(op.f('ix_research_line_program_id'), 'research_line', ['program_id'], unique=False, schema='pub')
    op.create_table('researcher',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('aliases', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_researcher')),
    schema='pub'
    )
    op.create_table('sdg',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.SmallInteger(), autoincrement=False, nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('short', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('color', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_sdg')),
    schema='pub'
    )
    op.create_table('snapshot',
    sa.Column('id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('program_id', sa.Integer(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('frozen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('manifest', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_snapshot')),
    schema='pub'
    )
    op.create_index(op.f('ix_snapshot_program_id'), 'snapshot', ['program_id'], unique=False, schema='pub')
    op.create_table('survey_link',
    sa.Column('program_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('changed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('program_id', name=op.f('pk_survey_link')),
    schema='pub'
    )
    op.create_table('topic',
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('label', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('terms', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('snapshot_id', 'id', name=op.f('pk_topic')),
    sa.UniqueConstraint('snapshot_id', 'run_id', 'code', name=op.f('uq_topic_snapshot_id_run_id_code')),
    schema='pub'
    )
    op.create_index(op.f('ix_topic_run_id'), 'topic', ['run_id'], unique=False, schema='pub')
    op.create_table('active_snapshot',
    sa.Column('program_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('snapshot_id', sa.Integer(), nullable=False),
    sa.Column('activated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['snapshot_id'], ['pub.snapshot.id'], name=op.f('fk_active_snapshot_snapshot_id_snapshot'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('program_id', name=op.f('pk_active_snapshot')),
    sa.UniqueConstraint('snapshot_id', name=op.f('uq_active_snapshot_snapshot_id')),
    schema='pub'
    )


def downgrade() -> None:
    op.drop_table('active_snapshot', schema='pub')
    op.drop_index(op.f('ix_topic_run_id'), table_name='topic', schema='pub')
    op.drop_table('topic', schema='pub')
    op.drop_table('survey_link', schema='pub')
    op.drop_index(op.f('ix_snapshot_program_id'), table_name='snapshot', schema='pub')
    op.drop_table('snapshot', schema='pub')
    op.drop_table('sdg', schema='pub')
    op.drop_table('researcher', schema='pub')
    op.drop_index(op.f('ix_research_line_program_id'), table_name='research_line', schema='pub')
    op.drop_table('research_line', schema='pub')
    op.drop_index(op.f('ix_related_work_related_paper_id'), table_name='related_work', schema='pub')
    op.drop_table('related_work', schema='pub')
    op.drop_table('program', schema='pub')
    op.drop_table('paper_topic', schema='pub')
    op.drop_table('paper_sdg', schema='pub')
    op.drop_table('paper_projection', schema='pub')
    op.drop_index(op.f('ix_paper_openalex_topic_openalex_topic_id'), table_name='paper_openalex_topic', schema='pub')
    op.drop_table('paper_openalex_topic', schema='pub')
    op.drop_index(op.f('ix_paper_line_line_id'), table_name='paper_line', schema='pub')
    op.drop_table('paper_line', schema='pub')
    op.drop_index(op.f('ix_paper_program_id'), table_name='paper', schema='pub')
    op.drop_table('paper', schema='pub')
    op.drop_table('openalex_trend', schema='pub')
    op.drop_index(op.f('ix_openalex_topic_parent_id'), table_name='openalex_topic', schema='pub')
    op.drop_table('openalex_topic', schema='pub')
    op.drop_index(op.f('ix_metric_topic_id'), table_name='metric', schema='pub')
    op.drop_index(op.f('ix_metric_run_id'), table_name='metric', schema='pub')
    op.drop_table('metric', schema='pub')
    op.drop_index(op.f('ix_literature_item_topic_id'), table_name='literature_item', schema='pub')
    op.drop_index(op.f('ix_literature_item_run_id'), table_name='literature_item', schema='pub')
    op.drop_index(op.f('ix_literature_item_paper_id'), table_name='literature_item', schema='pub')
    op.drop_table('literature_item', schema='pub')
    op.drop_index(op.f('ix_facet_run_id'), table_name='facet', schema='pub')
    op.drop_index(op.f('ix_facet_paper_id'), table_name='facet', schema='pub')
    op.drop_table('facet', schema='pub')
    op.drop_index(op.f('ix_authorship_researcher_id'), table_name='authorship', schema='pub')
    op.drop_index(op.f('ix_authorship_paper_id'), table_name='authorship', schema='pub')
    op.drop_table('authorship', schema='pub')
    op.drop_table('paper_topic', schema='work')
    op.drop_index(op.f('ix_paper_section_paper_id'), table_name='paper_section', schema='work')
    op.drop_index(op.f('ix_paper_section_file_id'), table_name='paper_section', schema='work')
    op.drop_table('paper_section', schema='work')
    op.drop_index(op.f('ix_metric_topic_id'), table_name='metric', schema='work')
    op.drop_index(op.f('ix_metric_run_id'), table_name='metric', schema='work')
    op.drop_table('metric', schema='work')
    op.drop_index(op.f('ix_literature_item_topic_id'), table_name='literature_item', schema='work')
    op.drop_index(op.f('ix_literature_item_run_id'), table_name='literature_item', schema='work')
    op.drop_index(op.f('ix_literature_item_paper_id'), table_name='literature_item', schema='work')
    op.drop_table('literature_item', schema='work')
    op.drop_index(op.f('ix_topic_run_id'), table_name='topic', schema='work')
    op.drop_table('topic', schema='work')
    op.drop_index(op.f('ix_snapshot_run_id'), table_name='snapshot', schema='work')
    op.drop_index(op.f('ix_snapshot_program_id'), table_name='snapshot', schema='work')
    op.drop_table('snapshot', schema='work')
    op.drop_index(op.f('ix_review_item_paper_id'), table_name='review_item', schema='work')
    op.drop_table('review_item', schema='work')
    op.drop_index(op.f('ix_related_work_related_paper_id'), table_name='related_work', schema='work')
    op.drop_table('related_work', schema='work')
    op.drop_table('paper_sdg', schema='work')
    op.drop_table('paper_projection', schema='work')
    op.drop_table('paper_profile', schema='work')
    op.drop_index(op.f('ix_paper_openalex_topic_openalex_topic_id'), table_name='paper_openalex_topic', schema='work')
    op.drop_table('paper_openalex_topic', schema='work')
    op.drop_index(op.f('ix_paper_line_line_id'), table_name='paper_line', schema='work')
    op.drop_table('paper_line', schema='work')
    op.drop_index(op.f('ix_paper_file_paper_id'), table_name='paper_file', schema='work')
    op.drop_table('paper_file', schema='work')
    op.drop_index(op.f('ix_facet_run_id'), table_name='facet', schema='work')
    op.drop_index(op.f('ix_facet_paper_id'), table_name='facet', schema='work')
    op.drop_table('facet', schema='work')
    op.drop_index(op.f('ix_embedding_paper_id'), table_name='embedding', schema='work')
    op.execute("DROP INDEX work.embedding_bge_m3_hnsw")
    op.drop_table('embedding', schema='work')
    op.drop_index(op.f('ix_authorship_researcher_id'), table_name='authorship', schema='work')
    op.drop_index(op.f('ix_authorship_paper_id'), table_name='authorship', schema='work')
    op.drop_table('authorship', schema='work')
    op.drop_index(op.f('ix_user_session_user_id'), table_name='user_session', schema='work')
    op.drop_table('user_session', schema='work')
    op.drop_index(op.f('ix_research_line_program_id'), table_name='research_line', schema='work')
    op.drop_table('research_line', schema='work')
    op.drop_index(op.f('ix_paper_program_id'), table_name='paper', schema='work')
    op.drop_table('paper', schema='work')
    op.drop_table('openalex_trend', schema='work')
    op.drop_index(op.f('ix_model_run_program_id'), table_name='model_run', schema='work')
    op.drop_table('model_run', schema='work')
    op.drop_table('login_attempt', schema='work')
    op.drop_index('uq_job_one_running', table_name='job', schema='work', postgresql_where=sa.text("status = 'running'"))
    op.drop_index('ix_job_queued', table_name='job', schema='work', postgresql_where=sa.text("status = 'queued'"))
    op.drop_index(op.f('ix_job_program_id'), table_name='job', schema='work')
    op.drop_table('job', schema='work')
    op.drop_index(op.f('ix_audit_event_user_id'), table_name='audit_event', schema='work')
    op.drop_table('audit_event', schema='work')
    op.drop_table('setting', schema='work')
    op.drop_table('sdg', schema='work')
    op.drop_table('researcher', schema='work')
    op.drop_table('program', schema='work')
    op.drop_table('openalex_vector', schema='work')
    op.drop_index(op.f('ix_openalex_topic_parent_id'), table_name='openalex_topic', schema='work')
    op.drop_table('openalex_topic', schema='work')
    op.drop_table('oai_record', schema='work')
    op.drop_index(op.f('ix_cache_kind'), table_name='cache', schema='work')
    op.drop_table('cache', schema='work')
    op.drop_table('app_user', schema='work')
    op.execute("DROP SCHEMA pub")
    op.execute("DROP SCHEMA work")
    op.execute("DROP EXTENSION IF EXISTS unaccent")
    op.execute("DROP EXTENSION IF EXISTS vector")
