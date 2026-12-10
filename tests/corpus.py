"""A program of 8 works on two clear themes, with the LLM and the encoders simulated, for the jobs built on a run."""
import json

import httpx
import numpy as np
import pytest
from sqlalchemy import select

from core.corpus import embeddings
from core.data.programs import by_collection, sync_programs
from core.db.models import Authorship, Embedding, ModelRun, Paper, PaperFile, PaperSection, Researcher
from core.llm import client
from tests.conftest import run_job
from tests.test_profiles import SOURCE, answer
from worker import handlers

THEMES = ["Silver nanoparticles showed antimicrobial activity against bacteria in wound dressings.",
          "Essential oil nanoemulsions reduced the biofilm of Candida yeasts in vitro."]


def axis(first: bool) -> list[float]:
    return [1.0, 0.0] + [0.0] * 1022 if first else [0.0, 1.0] + [0.0] * 1022


def silver(text: str) -> bool:
    """The silver theme, in an abstract, a Portuguese title or a profile ("metal or metal oxide nanoparticles")."""
    return any(word in text.lower() for word in ("silver", "prata", "metal"))


class FakeModel:
    def encode(self, texts, batch_size=8, normalize_embeddings=True, convert_to_numpy=True):
        return np.array([axis(silver(t)) for t in texts])


class FakeEncoder:
    def __init__(self, *args, **kwargs):
        self.model = FakeModel()

    def windows(self, text):
        return [text]

    def encode(self, texts):
        return self.model.encode(texts).tolist()


def reply(schema: dict, prompt: str) -> str:
    """What a sensible model answers: the theme's label, the topic whose label names the theme, or the profile."""
    if "pt" in schema["properties"]:
        titles = prompt.split("Titles:\n", 1)[1]
        theme = silver(titles)
        return json.dumps({"en": "silver wound dressings" if theme else "oil nanoemulsions",
                           "pt": "curativos com prata" if theme else "nanoemulsões de óleo"})
    if "topic" in schema["properties"]:
        abstract, options = prompt.split("\nAbstract: ")[1].split("\n\nTopics:\n")
        wanted = "Silver wound" if "Silver" in abstract else "Oil nano"
        return json.dumps({"topic": next(int(line.split(".")[0]) for line in options.splitlines() if wanted in line)})
    theme = "silver" in prompt.lower()
    return answer(nanosystem="metal or metal oxide nanoparticles" if theme else "nanoemulsions",
                  application="antimicrobial and antiparasitic" if theme else "skin, cosmetics and topical use")


@pytest.fixture
def corpus(db, monkeypatch):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    supervisor = Researcher(name="Carlos Souza")
    db.add(supervisor)
    for i in range(8):
        theme = THEMES[i % 2]
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{i}", oai_identifier=f"oai:x:{i}",
                      title="Curativo com prata" if i % 2 == 0 else "Nanoemulsão de óleo",
                      degree="master" if i < 6 else "doctorate", year=2010 + i, abstract_en=f"{theme} Work {i}.",
                      keywords_en=["nano"], text_status="full")
        db.add(paper)
        db.flush()
        db.add(Authorship(paper_id=paper.id, researcher_id=supervisor.id, role="advisor", position=0))
        pdf = PaperFile(paper_id=paper.id, original_name="x.pdf", access_status="on_disk", name_signal="neutral",
                        is_chosen=True)
        db.add(pdf)
        db.flush()
        for kind in ("resumo", "introduction", "conclusion"):
            db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind=kind, status="found",
                                text=f"{SOURCE}\n{theme}"))
        db.add(Embedding(paper_id=paper.id, model="bge-m3", input="abstract", vector=axis(i % 2 == 0)))
        db.add(Embedding(paper_id=paper.id, model="specter2", input="abstract", vector=axis(i % 2 == 0)[:768]))
    db.commit()

    def ollama(http, url, settings, system, prompt, schema, seed):
        return client.Answer("ollama", settings.model, reply(schema, prompt), 1.0, 900, 300, 10, "stop",
                             settings.options(seed))

    monkeypatch.setattr(client, "ollama", ollama)
    monkeypatch.setattr(client, "unload", lambda *args: None)
    monkeypatch.setattr(embeddings, "BgeM3", FakeEncoder)
    monkeypatch.setattr(embeddings, "Short", FakeEncoder)
    real_client = httpx.Client
    monkeypatch.setattr(handlers.httpx, "Client", lambda **kwargs: real_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))))
    yield db


@pytest.fixture
def modeled(corpus):
    """The corpus with its profiles and a chosen two-topic run (NMF on the abstracts: UMAP is not stable on 8 works)."""
    run_job(corpus.get_bind(), handlers.llm_profiles)
    run_job(corpus.get_bind(), handlers.topic_model, {"text": "abstract", "method": "nmf", "settings": [2],
                                                      "seeds": [0]})
    yield corpus, corpus.scalar(select(ModelRun.id))
