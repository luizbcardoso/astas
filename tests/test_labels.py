"""Topic labels by the LLM: codes by size, the rules a label must meet, and edits that a new run keeps."""
import json

import numpy as np
from sqlalchemy import select

from core.db.models import Topic
from core.llm import client
from core.model import labels
from tests.conftest import run_job
from worker import handlers


def test_nearest_orders_by_cosine_to_the_centre():
    vectors = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]])
    assert labels.nearest(vectors, 2) == [1, 0]


def test_parse_keeps_both_languages_in_sentence_case():
    assert labels.parse('{"en": "silver  nanoparticles.", "pt": "nanopartículas de prata"}') == {
        "en": "Silver nanoparticles", "pt": "Nanopartículas de prata"}
    assert labels.parse('{"en": "x"}') is None and labels.parse("no json") is None


def test_rules_reject_long_or_title_case_labels():
    assert labels.acceptable({"en": "Lipid nanocarriers for skin delivery", "pt": "Nanocarreadores lipídicos tópicos"})
    assert not labels.acceptable({"en": "Lipid Nanocarriers For Skin", "pt": "Nanocarreadores lipídicos"})
    assert not labels.acceptable({"en": "one two three four five six seven eight nine", "pt": "x"})
    assert labels.acceptable({"en": "Graphene interactions studied by DFT", "pt": "Interações do grafeno por DFT"})


def test_prompt_lists_terms_and_titles():
    text = labels.prompt(["essential_oil", "nanoemulsion"], ["Título A", "Título B"])
    assert text.startswith("Top terms: essential oil, nanoemulsion") and "- Título B" in text


def test_labels_job_orders_codes_by_size_and_labels_each_topic(modeled):
    db, run_id = modeled
    report = run_job(db.get_bind(), handlers.label_topics, {"run": run_id})
    assert report["invalid"] == [] and list(report["sizes"]) == ["T01", "T02"]
    assert report["sizes"]["T01"] >= report["sizes"]["T02"]
    topics = db.scalars(select(Topic).where(Topic.run_id == run_id).order_by(Topic.code)).all()
    assert {t.label["en"] for t in topics} == {"Silver wound dressings", "Oil nanoemulsions"}
    assert all(t.label["source"] == "llm" and t.label["llm"]["pt"] == t.label["pt"] for t in topics)
    assert all(t.label["attempts"] == 1 and t.label["within_rules"] for t in topics)
    labels.edit(topics[0], "custom label", "rótulo próprio")
    assert topics[0].label["source"] == "edited" and topics[0].label["llm"]["en"] != "Custom label"
    edited = (topics[0].label["en"], topics[0].label["pt"])
    db.commit()
    run_job(db.get_bind(), handlers.label_topics, {"run": run_id})
    db.refresh(topics[0])
    assert topics[0].label["source"] == "edited" and (topics[0].label["en"], topics[0].label["pt"]) == edited
    assert topics[0].label["llm"]["en"] in {"Silver wound dressings", "Oil nanoemulsions"}


def test_a_label_read_once_is_kept_when_later_answers_are_unreadable(modeled):
    db, run_id = modeled

    def ask(system: str, prompt: str, seed: int) -> client.Answer:
        content = json.dumps({"en": "Silver Wound Dressings", "pt": "x"}) if seed == 0 else '{"en": '
        return client.Answer("ollama", "m", content, 1.0)

    report = labels.run(db, run_id, ask, "m")
    topics = db.scalars(select(Topic).where(Topic.run_id == run_id)).all()
    assert report["invalid"] == [] and all(t.label["attempts"] == 3 and not t.label["within_rules"] for t in topics)


def test_labels_ask_again_with_another_seed_when_a_label_breaks_the_rules(modeled):
    db, run_id = modeled
    seeds = []

    def ask(system: str, prompt: str, seed: int) -> client.Answer:
        seeds.append(seed)
        en = "Silver Wound Dressings With Nanoparticles" if seed == 0 else "Silver"
        text = {"en": en, "pt": "x"}
        return client.Answer("ollama", "m", json.dumps(text), 1.0)

    report = labels.run(db, run_id, ask, "m")
    topics = db.scalars(select(Topic).where(Topic.run_id == run_id)).all()
    assert report["invalid"] == [] and seeds == [0, 1, 0, 1]
    assert all(t.label["attempts"] == 2 and t.label["en"] == "Silver" for t in topics)


def test_without_a_run_the_chosen_run_is_labelled(modeled):
    db, run_id = modeled
    assert run_job(db.get_bind(), handlers.label_topics)["run"] == run_id
