"""Tokens per section and the context fit, with a toy word-level tokenizer built here (no network)."""
import httpx
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from core.corpus import tokens
from core.data.programs import by_collection, sync_programs
from core.db.models import Paper, PaperFile, PaperSection


def toy() -> Tokenizer:
    model = Tokenizer(WordLevel({"[UNK]": 0, "nano": 1}, unk_token="[UNK]"))
    model.pre_tokenizer = Whitespace()
    return model


def test_count_ignores_special_tokens_and_empty_text():
    assert tokens.count(toy(), "nano partículas e filmes") == 4
    assert tokens.count(toy(), None) == 0


def test_the_tokenizer_file_is_downloaded_once(tmp_path):
    calls = []

    def answer(request: httpx.Request) -> httpx.Response:
        calls.append(request.url)
        return httpx.Response(200, content=toy().to_str().encode())

    with httpx.Client(transport=httpx.MockTransport(answer)) as client:
        tokens.tokenizer(client, tmp_path)
        loaded = tokens.tokenizer(client, tmp_path)
    assert len(calls) == 1 and str(calls[0]) == tokens.URL
    assert tokens.count(loaded, "nano nano") == 2


def test_distribution():
    assert tokens.distribution([]) is None
    assert tokens.distribution([1, 2, 3, 4, 100]) == {"n": 5, "min": 1, "median": 3, "p95": 100, "max": 100}


def test_sections_get_tokens_and_the_context_fit_is_reported(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    paper = Paper(program_id=program.id, handle="UFN-BDTD/1", oai_identifier="oai:x:1", title="T")
    db.add(paper)
    db.flush()
    pdf = PaperFile(paper_id=paper.id, original_name="x.pdf", access_status="on_disk", name_signal="neutral")
    db.add(pdf)
    db.flush()
    for kind, words in (("resumo", 100), ("introduction", 13_000), ("conclusion", 50), ("references", 5_000)):
        db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind=kind, status="found", char_count=words * 5,
                            text=" ".join(["nano"] * words)))
    db.flush()
    report = tokens.run(db, toy())
    assert report["context"]["max"] == 13_150
    assert report["tokens_per_kind"]["references"]["max"] == 5_000
    assert report["fit"]["over_budget"] == ["UFN-BDTD/1"] and report["fit"]["over_window"] == []
    assert report["chars_per_token"] == 5.0
