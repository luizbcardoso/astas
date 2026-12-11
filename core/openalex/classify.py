"""OpenAlex topic classifier v2 (github.com/ourresearch/openalex-topic-classification, release v2.0.0, MIT code and
Apache-2.0 weights): Qwen3-8B with a linear head over the 4,516 topics plus "not classifiable". The encoder is loaded
in 8 bits (bitsandbytes LLM.int8), about 8 GB of GPU memory; the input and the head are the release's
(`student/model.py`). The hosted API (`POST /text/topics`, US$ 0.01 a call, title plus abstract up to 2,000
characters) classifies without a GPU and whatever the local model cannot; its answers are cached.

`python -m core.openalex.classify` puts the release's files in `models/` and checks each one's sha256 against the
release manifest (`make openalex-classifier`).
"""
import hashlib
import json
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Cache, OpenAlexTopic, PaperOpenAlexTopic
from core.openalex.api import Api, short

MODEL_DIR = Path("models/openalex-topic-classifier-v2")
RELEASE_COMMIT = "98df3b96c36128819075dd86949c9f18411fab40"  # the repository at release v2.0.0, 2026-10-06
RELEASE_FILES = f"https://raw.githubusercontent.com/ourresearch/openalex-topic-classification/{RELEASE_COMMIT}/v2/"
MAX_TOKENS = 384  # the release's cut
API_CHARACTERS = 2000  # title plus abstract accepted by /text/topics
NOT_CLASSIFIABLE = "NOT_CLASSIFIABLE"
API_VERSION = "2"  # the hosted classifier, pinned to the release run locally (OpenAlex keeps version 1 to 2027-01-13)
TOP = 3  # topics stored per work

Scored = list[tuple[str, float]]


def work_text(title: str, abstract: str | None, venue: str | None = None) -> str:
    """The release's input, unchanged: title, abstract (first 4,000 characters, omitted when empty), venue."""
    parts = [f"Title: {title or '(none)'}"]
    if abstract:
        parts.append(f"Abstract: {abstract[:4000]}")
    parts.append(f"Venue: {venue or '(unknown)'}")
    return "\n".join(parts)


def api_abstract(title: str, abstract: str) -> str:
    """The abstract cut at the last whole word so that title + abstract fit the API."""
    room = API_CHARACTERS - len(title) - 1
    if len(abstract) <= room:
        return abstract
    cut = abstract[:room]
    return cut[:cut.rfind(" ")]


def class_ids(model_dir: Path = MODEL_DIR) -> list[str]:
    topics = json.loads((model_dir / "topics.json").read_text(encoding="utf-8"))
    return [t["id"] for t in topics] + [NOT_CLASSIFIABLE]


@dataclass
class Classifier:
    tokenizer: Any
    encoder: Any
    head: Any
    ids: list[str]

    def __call__(self, texts: Sequence[str], top: int = TOP) -> list[Scored]:
        import torch

        batch = self.tokenizer(list(texts), truncation=True, max_length=MAX_TOKENS, padding="longest",
                               return_tensors="pt")
        ids, mask = batch["input_ids"].to("cuda"), batch["attention_mask"].to("cuda")
        with torch.no_grad():
            hidden = self.encoder(input_ids=ids, attention_mask=mask).last_hidden_state
            last = hidden[torch.arange(hidden.shape[0], device=hidden.device), mask.sum(1) - 1].float()
            values, indexes = torch.softmax(self.head(last), 1).topk(top, 1)
        return [[(self.ids[i], round(v, 6)) for i, v in zip(row_i, row_v, strict=True)]
                for row_i, row_v in zip(indexes.tolist(), values.tolist(), strict=True)]


def load(model_dir: Path = MODEL_DIR) -> Classifier:
    import torch
    from safetensors.torch import load_file
    from transformers import AutoModel, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError("the local OpenAlex classifier runs in 8 bits on a GPU: without one, set OPENALEX_ROUTE=api")
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    tokenizer.padding_side = "right"
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    encoder = AutoModel.from_pretrained(model_dir, quantization_config=BitsAndBytesConfig(load_in_8bit=True),
                                        device_map="cuda", dtype=torch.bfloat16).eval()
    weights = load_file(str(model_dir / "head.safetensors"))
    head = torch.nn.Linear(weights["weight"].shape[1], weights["weight"].shape[0]).to("cuda")
    head.load_state_dict(weights)
    return Classifier(tokenizer, encoder, head.eval(), class_ids(model_dir))


def by_api(session: Session, api: Api, title: str, abstract: str) -> Scored:
    """Up to 3 topics from the hosted classifier (version 2), best first; an answer is kept, so a work is paid for
    once."""
    body = {"title": title, "abstract": api_abstract(title, abstract)}
    material = json.dumps({**body, "version": API_VERSION}, sort_keys=True)
    key = "openalex-text:" + hashlib.sha256(material.encode()).hexdigest()
    cached = session.get(Cache, key)
    if cached is None:
        cached = Cache(key=key, kind="openalex", value=api.post("text/topics", body, {"version": API_VERSION}))
        session.add(cached)
        session.commit()
    return [(short(t["id"]), float(t["score"])) for t in cached.value.get("topics", [])][:TOP]


def classify(session: Session, works: Sequence[tuple[str, str, str]],
             local: Callable[[Sequence[str]], list[Scored]] | None, api: Api | None, batch: int = 4,
             on_batch: Callable[[int], None] = lambda done: None) -> dict[str, tuple[str, Scored]]:
    """(handle, title, abstract) -> handle: (source, topics). The local model reads the API's input; a work it cannot
    classify, or every work when there is no local model, goes to the API. Works with no answer are left out."""
    found: dict[str, tuple[str, Scored]] = {}
    if local is not None:
        for start in range(0, len(works), batch):
            chunk = works[start:start + batch]
            texts = [work_text(title, api_abstract(title, abstract)) for _, title, abstract in chunk]
            for (handle, _, _), topics in zip(chunk, local(texts), strict=True):
                if topics and topics[0][0] != NOT_CLASSIFIABLE:
                    found[handle] = ("local", topics)
            on_batch(start + len(chunk))
    if api is not None:
        for number, (handle, title, abstract) in enumerate(works, start=1):
            if handle not in found and (topics := by_api(session, api, title, abstract)):
                found[handle] = ("api", topics)
            if local is None:
                on_batch(number)
    return found


def store(session: Session, papers: dict[str, int], found: dict[str, tuple[str, Scored]]) -> int:
    """Replaces the OpenAlex topics of the classified works (ranks 1-3); topics unknown to the taxonomy are skipped."""
    known = set(session.scalars(select(OpenAlexTopic.id).where(
        OpenAlexTopic.id.in_({t for _, topics in found.values() for t, _ in topics}))))
    session.execute(delete(PaperOpenAlexTopic).where(PaperOpenAlexTopic.paper_id.in_([papers[h] for h in found])))
    rows = [PaperOpenAlexTopic(paper_id=papers[handle], rank=rank, openalex_topic_id=topic, score=score,
                               source=source)
            for handle, (source, topics) in found.items()
            for rank, (topic, score) in enumerate([t for t in topics if t[0] in known], start=1)]
    session.add_all(rows)
    session.flush()
    return len(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 24), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(model_dir: Path = MODEL_DIR) -> int:
    """Downloads the release's model files that are missing or differ from the manifest; returns how many it checked."""
    with urllib.request.urlopen(RELEASE_FILES + "models/MANIFEST.json") as response:  # noqa: S310 - fixed https URL
        manifest = json.load(response)
    model_dir.mkdir(parents=True, exist_ok=True)
    checked = 0
    for asset, meta in manifest["assets"].items():
        if meta["group"] != "model":
            continue
        path = model_dir / asset.removeprefix("topic-classifier-v2__")
        if not (path.exists() and path.stat().st_size == meta["bytes"] and sha256(path) == meta["sha256"]):
            urllib.request.urlretrieve(manifest["base_url"] + asset, path)  # noqa: S310 - fixed https release URL
        if sha256(path) != meta["sha256"]:
            raise RuntimeError(f"sha256 mismatch for {path.name}")
        checked += 1
    urllib.request.urlretrieve(RELEASE_FILES + "data/topics/topics.json", model_dir / "topics.json")  # noqa: S310
    return checked


if __name__ == "__main__":
    print(json.dumps({"action": "openalex_classifier.fetched", "metric": {"files_checked": fetch()}}))
