"""Vectors of the works, stored in pgvector by encoder (`model`) and text (`input`).

`abstract`: the English title, abstract and keywords, for works with an English abstract. BGE-M3 reads up to 8192
tokens, so a longer text is cut into windows of that size and their normalised vectors are averaged. The 512-token
encoders: SPECTER2 on the bare English abstract (the space where topic separation is measured) and the e5
instruction model, whose instruction asks for the research theme. The LLM profiles get their vectors in the
profile job (`input` `profile`).
"""
import math
from collections.abc import Callable, Sequence
from typing import Any, Protocol

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Embedding, Paper, Program

MODEL = "bge-m3"
REPOSITORY = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"  # 2024-07-03
DIMENSIONS = 1024
MAX_TOKENS = 8192
ABSTRACT, PROFILE, METADATA, PROFILE_METADATA = "abstract", "profile", "metadata", "profile_metadata"


class Encoder(Protocol):
    def windows(self, text: str) -> list[str]: ...

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...


def device() -> str:
    """The GPU when there is one, else the CPU: the same code runs in both workers."""
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def cpu_precision() -> dict[str, str]:
    """Model arguments that load full precision on the CPU, where half precision is several times slower (e5:
    174 s in float16, 49 s in float32 for 64 texts); on the GPU each model keeps its own precision."""
    return {} if device() == "cuda" else {"torch_dtype": "float32"}


class BgeM3:
    """Sentence Transformers, half precision on the GPU and full precision on the CPU (which is slow in half)."""

    def __init__(self, cache: str = "models/huggingface") -> None:
        from sentence_transformers import SentenceTransformer

        where = device()
        self.model = SentenceTransformer(REPOSITORY, revision=REVISION, cache_folder=cache, device=where,
                                         model_kwargs={"torch_dtype": "float16" if where == "cuda" else "float32"})
        self.model.max_seq_length = MAX_TOKENS

    def windows(self, text: str) -> list[str]:
        tokenizer = self.model.tokenizer
        ids = tokenizer(text, add_special_tokens=False)["input_ids"]
        size = MAX_TOKENS - 2  # room for the start and end tokens
        return [tokenizer.decode(ids[start:start + size]) for start in range(0, max(len(ids), 1), size)]

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self.model.encode(list(texts), batch_size=1, normalize_embeddings=True, convert_to_numpy=True)
        return [vector.tolist() for vector in vectors]


def mean_normalised(vectors: list[list[float]]) -> list[float]:
    mean = [sum(values) / len(vectors) for values in zip(*vectors, strict=True)]
    norm = math.sqrt(sum(value * value for value in mean)) or 1.0
    return [value / norm for value in mean]


def abstract_text(paper: Paper) -> str | None:
    if not paper.abstract_en:
        return None
    parts = [paper.title_en, paper.abstract_en, "; ".join(paper.keywords_en or [])]
    return "\n\n".join(part for part in parts if part)


def metadata_language(paper: Paper) -> str:
    """The language of the `metadata` text: `en` with an English abstract, `pt` with only the Portuguese one, `title`
    when the work has no abstract at all (title and keywords only)."""
    if paper.abstract_en:
        return "en"
    return "pt" if paper.abstract_pt else "title"


def metadata_text(paper: Paper) -> str | None:
    """Every work's metadata, the text of the topics' first step: title, abstract and keywords in English, or in
    Portuguese when the work has no English abstract (the `abstract` text leaves those works out)."""
    language = metadata_language(paper)
    if language == "en":
        parts = [paper.title_en or paper.title, paper.abstract_en, "; ".join(paper.keywords_en or paper.keywords_pt)]
    else:
        parts = [paper.title, paper.abstract_pt, "; ".join(paper.keywords_pt or paper.keywords_en)]
    text = "\n\n".join(part for part in parts if part)
    return text or None


def embed(encoder: Encoder, content: str) -> tuple[list[float], int]:
    windows = encoder.windows(content)
    return mean_normalised(encoder.encode(windows)), len(windows)


def papers_to_process(session: Session) -> list[Paper]:
    return list(session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                                .where(Program.process_enabled).order_by(Paper.id)))


def run(session: Session, encoder: Encoder, on_paper: Callable[[int, int], None] | None = None) -> dict[str, Any]:
    """BGE-M3 vectors of the `abstract` text of every work to process, replacing earlier ones."""
    papers = papers_to_process(session)
    session.execute(delete(Embedding).where(Embedding.model == MODEL, Embedding.input == ABSTRACT,
                                            Embedding.paper_id.in_([p.id for p in papers])))
    embedded, skipped, windowed = 0, [], 0
    for index, paper in enumerate(papers, start=1):
        if on_paper:
            on_paper(index, len(papers))
        content = abstract_text(paper)
        if content is None:
            skipped.append(paper.handle)
            continue
        vector, windows = embed(encoder, content)
        windowed += windows > 1
        session.add(Embedding(paper_id=paper.id, model=MODEL, input=ABSTRACT, vector=vector))
        embedded += 1
    session.flush()
    return {"model": MODEL, "revision": REVISION, "embedded": embedded, "skipped": skipped,
            "texts_over_8192_tokens": windowed}


SPECTER2 = ("allenai/specter2_base", "3447645e1def9117997203454fa4495937bfbd83")  # 2024-12-04
E5_INSTRUCT = ("intfloat/multilingual-e5-large-instruct", "274baa43b0e13e37fafa6428dbc7938e62e5c439")  # 2025-07-10
INSTRUCTION = ("Instruct: Represent the research theme of this thesis: the nanosystem it studies, its application "
               "and its methods\nQuery: ")
SHORT_MAX_TOKENS = 512


class Short:
    """A 512-token encoder: SPECTER2 with CLS pooling or the e5 instruction model."""

    def __init__(self, repository: str, revision: str, cls_pooling: bool = False,
                 cache: str = "models/huggingface") -> None:
        from sentence_transformers import SentenceTransformer
        from sentence_transformers.sentence_transformer import modules as models

        if cls_pooling:
            transformer = models.Transformer(repository, max_seq_length=SHORT_MAX_TOKENS, cache_dir=cache,
                                             model_args={"revision": revision, **cpu_precision()},
                                             tokenizer_args={"revision": revision},
                                             config_args={"revision": revision})
            pooling = models.Pooling(transformer.get_word_embedding_dimension(), pooling_mode="cls")
            self.model = SentenceTransformer(modules=[transformer, pooling], device=device())
        else:
            self.model = SentenceTransformer(repository, revision=revision, cache_folder=cache, device=device(),
                                             model_kwargs=cpu_precision())
            self.model.max_seq_length = SHORT_MAX_TOKENS

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self.model.encode(list(texts), batch_size=8, normalize_embeddings=True, convert_to_numpy=True)
        return [vector.tolist() for vector in vectors]


def run_short(session: Session, model_name: str, input_name: str, encoder: Any, prefix: str = "",
              text_of: Callable[[Paper], str | None] = lambda paper: paper.abstract_en) -> int:
    """One vector per work from a short text (truncated at 512 tokens), replacing earlier ones of the same model."""
    papers = papers_to_process(session)
    chosen = [(paper, text) for paper in papers if (text := text_of(paper))]
    session.execute(delete(Embedding).where(Embedding.model == model_name, Embedding.input == input_name))
    for (paper, _), vector in zip(chosen, encoder.encode([prefix + text for _, text in chosen]), strict=True):
        session.add(Embedding(paper_id=paper.id, model=model_name, input=input_name, vector=vector))
    session.flush()
    return len(chosen)
