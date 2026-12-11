"""Vectors of the works: windows over 8192 tokens averaged, stored in pgvector by encoder and text.

A fake encoder stands for the models: each topic word is one axis.
"""
from collections.abc import Sequence

import pytest
from sqlalchemy import select

from core.corpus import embeddings
from core.data.programs import by_collection, sync_programs
from core.db.models import Embedding, Paper

AXES = ("prata", "ouro", "grafeno")


class Fake:
    def __init__(self, window_words: int = 1000) -> None:
        self.window_words = window_words

    def windows(self, text: str) -> list[str]:
        words = text.split()
        return [" ".join(words[i:i + self.window_words]) for i in range(0, len(words), self.window_words)]

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [float(text.count(axis)) + 0.01 for axis in AXES] + [0.0] * (embeddings.DIMENSIONS - 3)
            norm = sum(value * value for value in vector) ** 0.5
            vectors.append([value / norm for value in vector])
        return vectors


def test_mean_of_windows_is_normalised():
    assert embeddings.mean_normalised([[1.0, 0.0], [0.0, 1.0]]) == pytest.approx([2 ** -0.5, 2 ** -0.5])
    vector, windows = embeddings.embed(Fake(window_words=2), "prata prata ouro ouro")
    assert windows == 2 and abs(sum(v * v for v in vector) - 1) < 1e-9


def add(db, program, number, abstract_en):
    paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}", title="T",
                  title_en="Title", abstract_en=abstract_en, keywords_en=["nano"])
    db.add(paper)
    return paper


def test_abstracts_are_embedded_and_works_without_one_skipped(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    add(db, program, 919, "silver prata prata")
    add(db, program, 500, "gold ouro")
    add(db, program, 501, None)
    db.flush()
    seen = []
    report = embeddings.run(db, Fake(), lambda done, total: seen.append((done, total)))
    assert seen[-1] == (3, 3)
    assert report["embedded"] == 2 and report["skipped"] == ["UFN-BDTD/501"]
    assert set(db.scalars(select(Embedding.input))) == {"abstract"}
    assert embeddings.run(db, Fake())["embedded"] == 2
    assert len(db.scalars(select(Embedding)).all()) == 2


def test_short_vectors_use_their_own_text_and_prefix(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    add(db, program, 919, "prata")
    add(db, program, 501, None)
    db.flush()
    seen = []

    class Short:
        def encode(self, texts):
            seen.extend(texts)
            return [[1.0, 0.0]] * len(texts)

    assert embeddings.run_short(db, "specter2", "abstract", Short()) == 1
    assert embeddings.run_short(db, "e5-instruct", "abstract", Short(), "Q: ", embeddings.abstract_text) == 1
    assert seen == ["prata", "Q: Title\n\nprata\n\nnano"]


def test_the_abstract_text_needs_the_english_abstract():
    paper = Paper(handle="x", title="T", title_en=None, abstract_en="Abstract.", keywords_en=["a", "b"])
    assert embeddings.abstract_text(paper) == "Abstract.\n\na; b"
    assert embeddings.abstract_text(Paper(handle="y", title="T", abstract_en=None)) is None


def test_device_is_the_gpu_only_when_there_is_one(monkeypatch):
    import torch

    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert embeddings.device() == "cpu"
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    assert embeddings.device() == "cuda"


def test_full_precision_only_on_the_cpu(monkeypatch):
    monkeypatch.setattr(embeddings, "device", lambda: "cpu")
    assert embeddings.cpu_precision() == {"torch_dtype": "float32"}
    monkeypatch.setattr(embeddings, "device", lambda: "cuda")
    assert embeddings.cpu_precision() == {}


def test_the_metadata_text_falls_back_to_portuguese_then_to_the_title():
    english = Paper(handle="x", title="Título", title_en="Title", abstract_en="Abstract.", abstract_pt="Resumo.",
                    keywords_en=[], keywords_pt=["prata"])
    assert embeddings.metadata_text(english) == "Title\n\nAbstract.\n\nprata"
    assert embeddings.metadata_language(english) == "en"
    portuguese = Paper(handle="y", title="Título", abstract_en=None, abstract_pt="Resumo.", keywords_en=["silver"],
                       keywords_pt=["prata"])
    assert embeddings.metadata_text(portuguese) == "Título\n\nResumo.\n\nprata"
    assert embeddings.metadata_language(portuguese) == "pt"
    bare = Paper(handle="z", title="Título", abstract_en=None, abstract_pt=None, keywords_en=[], keywords_pt=[])
    assert embeddings.metadata_text(bare) == "Título" and embeddings.metadata_language(bare) == "title"
