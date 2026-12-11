"""The data model. Each entity is a column mixin; its `work` and `pub` classes are built from it."""
from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Float, ForeignKey, Index, LargeBinary, SmallInteger, Text, func, text
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from core.db.base import PubBase, Snapshotted, WorkBase, ref, table_args

NOW = func.now()
EMPTY_JSON = text("'{}'::jsonb")
EMPTY_LIST = text("'{}'::text[]")


# ---------- entities copied to pub ----------

class ProgramColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    collection: Mapped[str]
    slug: Mapped[str]
    acronym: Mapped[str]
    name: Mapped[dict[str, Any]]
    former_names: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    description: Mapped[dict[str, Any] | None]
    founded_on: Mapped[date | None]
    logo: Mapped[dict[str, Any] | None]
    is_validated: Mapped[bool] = mapped_column(server_default=text("false"))

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, unique=(("collection",), ("slug",)))


class PaperColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = ref("program")
    handle: Mapped[str]
    oai_identifier: Mapped[str]
    degree: Mapped[str | None]
    year: Mapped[int | None]
    year_source: Mapped[str | None]
    language: Mapped[str | None]
    text_status: Mapped[str | None]
    defended_on: Mapped[date | None]
    title: Mapped[str]
    title_en: Mapped[str | None]
    abstract_pt: Mapped[str | None]
    abstract_en: Mapped[str | None]
    keywords_pt: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    keywords_en: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    committee: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    access_rights: Mapped[str | None]
    embargo_until: Mapped[date | None]
    funding: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    research_line: Mapped[str | None]
    program_name: Mapped[str | None]
    merged_handles: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)
    source_url: Mapped[str | None]
    provenance: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(
            cls,
            choices={
                "degree": ("master", "doctorate"),
                "year_source": ("metadata", "duplicate", "cover"),
                "text_status": ("full", "partial_only", "none"),
            },
            unique=(("handle",), ("oai_identifier",)),
        )


class ResearcherColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    aliases: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)


class AuthorshipColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = ref("paper")
    researcher_id: Mapped[int] = ref("researcher")
    role: Mapped[str]
    position: Mapped[int] = mapped_column(server_default=text("0"))

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(
            cls, choices={"role": ("author", "advisor", "co_advisor")}, unique=(("paper_id", "researcher_id", "role"),)
        )


class TopicColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = ref("model_run")
    code: Mapped[str]
    label: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    terms: Mapped[list[str]] = mapped_column(server_default=EMPTY_LIST)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, unique=(("run_id", "code"),))


class PaperTopicColumns:
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    topic_id: Mapped[int] = ref("topic", primary_key=True)
    weight: Mapped[float] = mapped_column(Float)
    is_primary: Mapped[bool] = mapped_column(server_default=text("false"))


class OpenAlexTopicColumns:
    id: Mapped[str] = mapped_column(primary_key=True)
    level: Mapped[str]
    name: Mapped[str]
    parent_id: Mapped[str | None] = ref("openalex_topic", nullable=True, kind=Text, ondelete="RESTRICT")

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"level": ("domain", "field", "subfield", "topic")})


class PaperOpenAlexTopicColumns:
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    rank: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    openalex_topic_id: Mapped[str] = ref("openalex_topic", kind=Text, ondelete="RESTRICT")
    score: Mapped[float] = mapped_column(Float)
    source: Mapped[str]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"source": ("local", "api")}, checks={"rank": "rank BETWEEN 1 AND 3"})


class SdgColumns:
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    name: Mapped[dict[str, Any]]
    short: Mapped[dict[str, Any]]
    color: Mapped[str]


class PaperSdgColumns:
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    sdg_id: Mapped[int] = ref("sdg", primary_key=True, kind=SmallInteger, ondelete="RESTRICT")
    score: Mapped[float] = mapped_column(Float)
    source: Mapped[str]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"source": ("local", "api")})


class FacetColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = ref("model_run")
    paper_id: Mapped[int] = ref("paper")
    kind: Mapped[str]
    value: Mapped[dict[str, Any]]
    evidence: Mapped[str | None]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"kind": ("nanosystem", "application", "methods")})


class OpenAlexTrendColumns:
    openalex_topic_id: Mapped[str] = ref("openalex_topic", primary_key=True, kind=Text)
    year: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    scope: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int]
    share: Mapped[float] = mapped_column(Float)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"scope": ("world", "brazil")})


class RelatedWorkColumns:
    run_id: Mapped[int] = ref("model_run", primary_key=True)
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    rank: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    related_paper_id: Mapped[int] = ref("paper")
    similarity: Mapped[float] = mapped_column(Float)


class PaperProjectionColumns:
    run_id: Mapped[int] = ref("model_run", primary_key=True)
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)


class LiteratureItemColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = ref("model_run")
    topic_id: Mapped[int | None] = ref("topic", nullable=True)
    paper_id: Mapped[int | None] = ref("paper", nullable=True)
    rank: Mapped[int] = mapped_column(SmallInteger)
    openalex_work_id: Mapped[str]
    title: Mapped[str]
    year: Mapped[int | None]
    doi: Mapped[str | None]
    venue: Mapped[str | None]
    score: Mapped[float] = mapped_column(Float)
    reason: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)


class MetricColumns:
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = ref("model_run")
    topic_id: Mapped[int | None] = ref("topic", nullable=True)
    name: Mapped[str]
    value: Mapped[float] = mapped_column(Float)


# ---------- work ----------

class Program(ProgramColumns, WorkBase):
    __tablename__ = "program"
    survey_url: Mapped[str | None]
    process_enabled: Mapped[bool] = mapped_column(server_default=text("false"))
    publish_enabled: Mapped[bool] = mapped_column(server_default=text("false"))


class Paper(PaperColumns, WorkBase):
    __tablename__ = "paper"


class Researcher(ResearcherColumns, WorkBase):
    __tablename__ = "researcher"


class Authorship(AuthorshipColumns, WorkBase):
    __tablename__ = "authorship"


class PaperFile(WorkBase):
    __tablename__ = "paper_file"
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = ref("paper")
    original_name: Mapped[str]
    bundle: Mapped[str] = mapped_column(server_default="ORIGINAL")
    path: Mapped[str | None]
    md5: Mapped[str | None]
    sha256: Mapped[str | None]
    source_url: Mapped[str | None]
    name_signal: Mapped[str]
    access_status: Mapped[str]
    page_count: Mapped[int | None]
    page_sources: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    is_chosen: Mapped[bool] = mapped_column(server_default=text("false"))
    choice_reason: Mapped[str | None]
    needs_review: Mapped[bool] = mapped_column(server_default=text("false"))

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={
            "name_signal": ("partial", "full", "neutral"),
            "access_status": ("on_disk", "embargoed", "missing"),
        })


class PaperSection(WorkBase):
    __tablename__ = "paper_section"
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = ref("paper")
    file_id: Mapped[int] = ref("paper_file")
    kind: Mapped[str]
    title: Mapped[str | None]
    first_page: Mapped[int | None]
    last_page: Mapped[int | None]
    method: Mapped[str | None]
    status: Mapped[str]
    char_count: Mapped[int] = mapped_column(server_default=text("0"))
    tokens: Mapped[int | None]
    text: Mapped[str | None]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(
            cls,
            choices={
                "kind": ("resumo", "abstract", "introduction", "objectives", "methods", "results", "articles",
                         "conclusion", "references"),
                "method": ("outline", "toc", "pattern", "front"),
                "status": ("found", "omitted", "out_of_range"),
            },
            unique=(("file_id", "kind"),),
        )


class ModelRun(WorkBase):
    __tablename__ = "model_run"
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = ref("program")
    params: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    status: Mapped[str] = mapped_column(server_default="queued")
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


class Topic(TopicColumns, WorkBase):
    __tablename__ = "topic"


class PaperTopic(PaperTopicColumns, WorkBase):
    __tablename__ = "paper_topic"


class OpenAlexTopic(OpenAlexTopicColumns, WorkBase):
    __tablename__ = "openalex_topic"


class PaperOpenAlexTopic(PaperOpenAlexTopicColumns, WorkBase):
    __tablename__ = "paper_openalex_topic"


class Sdg(SdgColumns, WorkBase):
    __tablename__ = "sdg"


class PaperSdg(PaperSdgColumns, WorkBase):
    __tablename__ = "paper_sdg"


class Snapshot(WorkBase):
    __tablename__ = "snapshot"
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = ref("program")
    run_id: Mapped[int] = ref("model_run", ondelete="RESTRICT")
    version: Mapped[int]
    status: Mapped[str] = mapped_column(server_default="draft")
    published_at: Mapped[datetime | None]
    frozen_at: Mapped[datetime | None]
    manifest: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(
            cls, choices={"status": ("draft", "published", "archived")}, unique=(("program_id", "version"),)
        )


class User(WorkBase):
    __tablename__ = "app_user"  # "user" is reserved in PostgreSQL
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)
    last_login_at: Mapped[datetime | None]


class UserSession(WorkBase):
    __tablename__ = "user_session"
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, primary_key=True)
    user_id: Mapped[int] = ref("app_user")
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)
    expires_at: Mapped[datetime]
    last_seen_at: Mapped[datetime] = mapped_column(server_default=NOW)


class LoginAttempt(WorkBase):
    __tablename__ = "login_attempt"
    user_id: Mapped[int] = ref("app_user", primary_key=True)
    failures: Mapped[int] = mapped_column(server_default=text("0"))
    last_failure_at: Mapped[datetime | None]
    locked_until: Mapped[datetime | None]


class Setting(WorkBase):
    __tablename__ = "setting"
    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[dict[str, Any]]
    updated_at: Mapped[datetime] = mapped_column(server_default=NOW, onupdate=func.now())


class Job(WorkBase):
    __tablename__ = "job"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str]
    program_id: Mapped[int | None] = ref("program", nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    status: Mapped[str] = mapped_column(server_default="queued")
    progress: Mapped[float] = mapped_column(Float, server_default=text("0"))
    log: Mapped[str] = mapped_column(server_default="")
    error: Mapped[str | None]
    result: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    worker: Mapped[str | None]
    cancel_requested: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)
    started_at: Mapped[datetime | None]
    heartbeat_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]

    @declared_attr.directive
    def __table_args__(cls):
        return (
            *table_args(cls, choices={"status": ("queued", "running", "done", "failed", "cancelled")}),
            Index("uq_job_one_running", "status", unique=True, postgresql_where=text("status = 'running'")),
            Index("ix_job_queued", "id", postgresql_where=text("status = 'queued'")),
        )


class AuditEvent(WorkBase):
    __tablename__ = "audit_event"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(server_default=NOW)
    user_id: Mapped[int | None] = ref("app_user", nullable=True, ondelete="SET NULL")
    action: Mapped[str]
    target: Mapped[str | None]
    detail: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)


class ReviewItem(WorkBase):
    __tablename__ = "review_item"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str]
    paper_id: Mapped[int | None] = ref("paper", nullable=True)
    detail: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    status: Mapped[str] = mapped_column(server_default="open")
    resolution: Mapped[dict[str, Any] | None]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)
    resolved_at: Mapped[datetime | None]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"status": ("open", "resolved", "dismissed")})


class Metric(MetricColumns, WorkBase):
    __tablename__ = "metric"


class PaperProfile(WorkBase):
    """The LLM's research-theme profile of a work, with the evidence check of each field and the modeling text
    assembled from the fields whose evidence was found. `input` is what the LLM read: `pdf` (metadata and the PDF's
    resumo, introduction and conclusion: the AI summary) or `metadata` (title, keywords and abstracts only)."""

    __tablename__ = "paper_profile"
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    input: Mapped[str] = mapped_column(primary_key=True, server_default="pdf")
    provider: Mapped[str]
    model: Mapped[str]
    profile: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    evidence: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    text: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"input": ("pdf", "metadata")})


class Embedding(WorkBase):
    """Every vector of every encoder, by the text it encodes (`input`)."""

    __tablename__ = "embedding"
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = ref("paper")
    model: Mapped[str]
    input: Mapped[str]
    vector: Mapped[list[float]]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, unique=(("paper_id", "model", "input"),))


class Facet(FacetColumns, WorkBase):
    __tablename__ = "facet"


class OpenAlexTrend(OpenAlexTrendColumns, WorkBase):
    __tablename__ = "openalex_trend"


class RelatedWork(RelatedWorkColumns, WorkBase):
    __tablename__ = "related_work"


class PaperProjection(PaperProjectionColumns, WorkBase):
    __tablename__ = "paper_projection"


class LiteratureItem(LiteratureItemColumns, WorkBase):
    __tablename__ = "literature_item"


class OaiRecord(WorkBase):
    __tablename__ = "oai_record"
    identifier: Mapped[str] = mapped_column(primary_key=True)
    datestamp: Mapped[datetime]
    set_spec: Mapped[str | None]
    xml: Mapped[str]
    sha256: Mapped[str]
    deleted: Mapped[bool] = mapped_column(server_default=text("false"))
    harvested_at: Mapped[datetime] = mapped_column(server_default=NOW)


class Cache(WorkBase):
    __tablename__ = "cache"
    key: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(index=True)
    value: Mapped[dict[str, Any]]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)


class OpenAlexVector(WorkBase):
    """Vectors of OpenAlex articles found by the literature job, kept so a new run encodes only new articles; `model`
    names the encoder and its token limit."""

    __tablename__ = "openalex_vector"
    openalex_work_id: Mapped[str] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(primary_key=True)
    vector: Mapped[list[float]]
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)


# ---------- pub: what the dashboard reads ----------

class PubSnapshot(PubBase):
    """Snapshots present in `pub`; the version and dates shown with the data."""

    __tablename__ = "snapshot"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    program_id: Mapped[int] = mapped_column(index=True)
    version: Mapped[int]
    published_at: Mapped[datetime]
    frozen_at: Mapped[datetime | None]
    manifest: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)


class ActiveSnapshot(PubBase):
    """The only source of what is live per program."""

    __tablename__ = "active_snapshot"
    program_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("pub.snapshot.id", ondelete="RESTRICT"), unique=True)
    activated_at: Mapped[datetime] = mapped_column(server_default=NOW)


class PubProgram(Snapshotted, ProgramColumns, PubBase):
    __tablename__ = "program"


class SurveyLink(PubBase):
    """A program's questionnaire link, outside the snapshots so it can be set after a version is frozen; the dashboard
    shows the invitation only when there is one."""

    __tablename__ = "survey_link"
    program_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    url: Mapped[str]
    changed_at: Mapped[datetime] = mapped_column(server_default=NOW)


class PubPaper(Snapshotted, PaperColumns, PubBase):
    __tablename__ = "paper"
    pdf_url: Mapped[str | None]  # the chosen PDF on TEDE, set at publication for open works
    title_display: Mapped[str | None]  # a title in capitals, in sentence case, set at publication


class PubResearcher(Snapshotted, ResearcherColumns, PubBase):
    __tablename__ = "researcher"


class PubAuthorship(Snapshotted, AuthorshipColumns, PubBase):
    __tablename__ = "authorship"


class PubTopic(Snapshotted, TopicColumns, PubBase):
    __tablename__ = "topic"


class PubPaperTopic(Snapshotted, PaperTopicColumns, PubBase):
    __tablename__ = "paper_topic"


class PubOpenAlexTopic(Snapshotted, OpenAlexTopicColumns, PubBase):
    __tablename__ = "openalex_topic"


class PubPaperOpenAlexTopic(Snapshotted, PaperOpenAlexTopicColumns, PubBase):
    __tablename__ = "paper_openalex_topic"


class PubSdg(Snapshotted, SdgColumns, PubBase):
    __tablename__ = "sdg"


class PubPaperSdg(Snapshotted, PaperSdgColumns, PubBase):
    __tablename__ = "paper_sdg"


class PubFacet(Snapshotted, FacetColumns, PubBase):
    __tablename__ = "facet"


class PubOpenAlexTrend(Snapshotted, OpenAlexTrendColumns, PubBase):
    __tablename__ = "openalex_trend"


class PubRelatedWork(Snapshotted, RelatedWorkColumns, PubBase):
    __tablename__ = "related_work"


class PubPaperProjection(Snapshotted, PaperProjectionColumns, PubBase):
    __tablename__ = "paper_projection"


class PubLiteratureItem(Snapshotted, LiteratureItemColumns, PubBase):
    __tablename__ = "literature_item"


class PubMetric(Snapshotted, MetricColumns, PubBase):
    __tablename__ = "metric"


class ResearchLine(WorkBase):
    """A research line of a program as the CAPES catalogue of theses and dissertations records it
    (`NM_LINHA_PESQUISA`), with the years and number of the program's works it was given to."""

    __tablename__ = "research_line"
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = ref("program")
    name: Mapped[str]
    first_year: Mapped[int | None]
    last_year: Mapped[int | None]
    works: Mapped[int] = mapped_column(server_default=text("0"))

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, unique=(("program_id", "name"),))


class PaperLine(WorkBase):
    """The research line of a work, optional: observed in the CAPES catalogue (`capes`) or assigned without seeing
    it by a method (`embedding`, `llm`); `line_id` is null when the method answers that no line fits."""

    __tablename__ = "paper_line"
    paper_id: Mapped[int] = ref("paper", primary_key=True)
    source: Mapped[str] = mapped_column(primary_key=True)
    line_id: Mapped[int | None] = ref("research_line", nullable=True)
    score: Mapped[float | None]
    detail: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_JSON)
    created_at: Mapped[datetime] = mapped_column(server_default=NOW)

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"source": ("capes", "llm")})


class PubResearchLine(Snapshotted, PubBase):
    """A program's research line as the dashboard shows it: the CAPES name in Portuguese and English
    (`config/research_lines.yaml`), `position` 1 for the line with the most works."""

    __tablename__ = "research_line"
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = mapped_column(index=True)
    label: Mapped[dict[str, Any]]
    position: Mapped[int]


class PubPaperLine(Snapshotted, PubBase):
    """The line shown for a work: the catalogue's (`capes`) when it records one, otherwise the LLM's (`llm`),
    which may be no line (`line_id` null)."""

    __tablename__ = "paper_line"
    paper_id: Mapped[int] = mapped_column(primary_key=True)
    line_id: Mapped[int | None] = mapped_column(index=True)
    source: Mapped[str]

    @declared_attr.directive
    def __table_args__(cls):
        return table_args(cls, choices={"source": ("capes", "llm")})
