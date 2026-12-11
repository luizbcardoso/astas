"""The job kinds the worker runs, each a thin handler over `core`."""
from collections import Counter

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from core import publication
from core.config import get_settings
from core.corpus import abstracts, dspace, embeddings, tokens
from core.corpus import run as corpus
from core.data import capes, clean, files, load, oai, pipeline, webcheck
from core.data.programs import by_collection, load_config, sync_programs
from core.data.tede import Tede
from core.db.models import ModelRun, Paper, PaperProfile, Program
from core.jobs import Handler, JobContext
from core.llm import client, profile, profiles
from core.model import facets, grid, labels, lines, reassign, similar
from core.openalex import classify, literature, match, sdg, taxonomy, trends
from core.openalex.api import Api

USER_AGENT = "ASTAS research harvester (UFN)"


def http_client() -> httpx.Client:
    return httpx.Client(timeout=90, headers={"User-Agent": USER_AGENT}, follow_redirects=True)


def harvest(context: JobContext) -> None:
    """`mode` is `incremental` (default: from the last datestamp) or `full`."""
    settings = get_settings()
    mode = context.params.get("mode", "incremental")

    def on_page(result: oai.HarvestResult) -> None:
        context.check_cancel()
        if result.complete_list_size:
            context.progress(result.received / result.complete_list_size)
        context.log("harvest.page", page=result.pages, received=result.received)

    with Session(context.engine) as session, http_client() as client:
        sync_programs(session)
        context.metric["identify"] = oai.identify(client, settings.tede_oai_url)
        result = oai.harvest(session, client, settings.tede_oai_url, settings.tede_metadata_prefix, mode, on_page)
        session.commit()
    context.metric.update(result.as_dict())
    if result.mode == "full" and result.received != result.complete_list_size:
        raise RuntimeError(f"incomplete harvest: {result.received} of {result.complete_list_size}")


def web_check(context: JobContext) -> None:
    """Each collection's OAI-PMH count against the TEDE web listing."""
    collections = [entry["collection"] for entry in load_config()]
    with Session(context.engine) as session, http_client() as client:
        report = webcheck.compare(session, client, get_settings().tede_oai_url, collections)
    context.metric["collections"] = report
    context.metric["mismatches"] = sum(entry["oai"] != entry["web"] for entry in report.values())
    context.log("web_check.done", mismatches=context.metric["mismatches"])


def clean_records(context: JobContext) -> None:
    """Rebuilds the clean data from the harvested records, loads it and syncs the PDFs."""
    audit = clean.Audit()
    with Session(context.engine) as session, http_client() as client:
        records = pipeline.build_records(session, audit)
        context.metric["cleaning"] = pipeline.cleaning_report(records, audit)
        context.progress(0.1)
        tede = tede_for(session, client)
        found = pipeline.unify_people(records, tede, audit)
        session.commit()
        context.metric["people"] = pipeline.people_report(found)
        context.metric["typo_merges"] = [(r["given"], r["other"]) for r in found.typo_review
                                         if r["decision"] == "merge"]
        context.progress(0.5)
        unique, duplicates = pipeline.deduplicate(records, found, tede, audit)
        session.commit()
        context.metric["dedup"] = pipeline.dedup_report(records, unique, duplicates)
        context.metric["merge"] = {rule: audit.counts[rule] for rule in (
            "merge_backfill", "merge_conflict", "merge_author_from_twin", "merge_author_from_pdf")}
        context.progress(0.7)
        names = {entry["collection"]: entry.get("former_names", []) + [entry["name_pt"]] for entry in load_config()}
        dates = pipeline.dates_and_programs(records, unique, tede, names, audit)
        context.metric["dates"] = dates
        context.metric["tede_fetched"] = tede.fetched
        context.progress(0.8)
        sync_programs(session)
        papers, ids = load.load_papers(session, unique, by_collection(session))
        context.metric["load"] = {
            **papers, **load.load_people(session, unique, found, ids),
            "files": load.load_files(session, unique, ids),
            "review": load.load_review(session, load.review_items(found, duplicates, dates, audit), ids),
            "audit_events": load.load_audit(session, audit, context.id),
        }
        session.commit()
        context.log("clean.loaded", papers=papers["loaded"])
        context.metric["files"] = sync_pdfs(context, session, client)
    context.metric["abstract_language_handles"] = [
        (event["handle"], event["field"], event["detected"]) for event in audit.events
        if event["rule"] == "abstract_language"]
    context.metric["funding_dropped_values"] = [event["value"] for event in audit.events
                                                if event["rule"] == "funding_dropped"]
    context.log("clean.done", records=len(records))


def sync_pdfs(context: JobContext, session: Session, client: httpx.Client) -> dict[str, int]:
    def on_file(done: int, total: int) -> None:
        context.progress(0.9 + 0.1 * done / total)
        if done % 25 == 0:
            session.commit()
            context.log("files.progress", done=done, of=total)

    counts = files.sync(session, client, context.check_cancel, on_file)
    session.commit()
    return counts


def tede_for(session: Session, client: httpx.Client) -> Tede:
    return Tede(session, client, webcheck.web_base(get_settings().tede_oai_url).removesuffix("/handle/UFN-BDTD"))


def extract_texts(context: JobContext) -> None:
    """The final version of each work, its sections and the source of its English abstract."""
    with Session(context.engine) as session, http_client() as client:
        def on_paper(done: int, total: int) -> None:
            context.progress(done / total)
            if done % 25 == 0:
                session.commit()
                context.log("extract.progress", done=done, of=total)

        tede = tede_for(session, client)
        context.metric.update(corpus.run(session, context.check_cancel, on_paper, dspace.from_tede(session, tede)))
        context.metric["abstract_en"] = abstracts.run(session)
        session.commit()
    context.log("extract.done", papers=context.metric["papers"])


def count_tokens(context: JobContext) -> None:
    """Qwen3 tokens of every section, and whether each work's profile context fits the LLM window."""
    with Session(context.engine) as session, http_client() as client:
        context.metric.update(tokens.run(session, tokens.tokenizer(client)))
        session.commit()
    context.log("tokens.done", works=context.metric["context"]["n"] if context.metric["context"] else 0)


def embed(context: JobContext) -> None:
    """Vectors of each work's English abstract (BGE-M3, SPECTER2 and the e5 instruction model) and the e5 vector of its
    `metadata` text (English, or Portuguese without an English abstract)."""
    with Session(context.engine) as session:
        def on_paper(done: int, total: int) -> None:
            context.check_cancel()
            context.progress(0.6 * done / total)

        context.metric["bge-m3"] = embeddings.run(session, embeddings.BgeM3(), on_paper)
        session.commit()
        specter = embeddings.Short(*embeddings.SPECTER2, cls_pooling=True)
        context.metric["specter2"] = embeddings.run_short(session, "specter2", embeddings.ABSTRACT, specter)
        session.commit()
        del specter
        context.progress(0.8)
        e5 = embeddings.Short(*embeddings.E5_INSTRUCT)
        context.metric["e5-instruct"] = embeddings.run_short(session, "e5-instruct", embeddings.ABSTRACT, e5,
                                                             embeddings.INSTRUCTION, embeddings.abstract_text)
        session.commit()
        context.metric["e5-instruct metadata"] = embeddings.run_short(
            session, "e5-instruct", embeddings.METADATA, e5, embeddings.INSTRUCTION, embeddings.metadata_text)
        context.metric["metadata_language"] = dict(Counter(
            embeddings.metadata_language(p) for p in embeddings.papers_to_process(session)))
        session.commit()
    context.log("embed.done", works=context.metric["bge-m3"]["embedded"])


def llm_profiles(context: JobContext) -> None:
    """The LLM's research-theme profile of every work with a full version (`input` pdf, the default: the AI summary),
    or of every work from its metadata only (`input` metadata, the ablation), then its BGE-M3 and e5 vectors."""
    settings = client.primary("profile", think=True)
    source = context.params.get("input", "pdf")
    vector_input = embeddings.PROFILE if source == "pdf" else embeddings.PROFILE_METADATA
    with Session(context.engine) as session, httpx.Client(timeout=1800) as http:
        def ask(work: profiles.Work) -> client.Answer:
            context.check_cancel()
            answer, _ = client.ask(session, http, settings, profile.INSTRUCTIONS, work.context, profile.SCHEMA,
                                   valid=lambda content: profile.parse(content) is not None)
            session.commit()
            return answer

        def on_work(done: int, total: int) -> None:
            context.progress(0.9 * done / total)
            if done % 10 == 0:
                context.log("profiles.progress", done=done, of=total)

        context.metric.update(profiles.run(session, ask, on_work, source))
        session.commit()
        client.release(http, settings)
        texts = dict(session.execute(select(PaperProfile.paper_id, PaperProfile.text)
                                     .where(PaperProfile.input == source)).all())

        def text_of(paper: Paper) -> str | None:
            return texts.get(paper.id)

        bge = embeddings.Short(embeddings.REPOSITORY, embeddings.REVISION)
        context.metric["vectors"] = {
            "bge-m3": embeddings.run_short(session, "bge-m3", vector_input, bge, "", text_of),
            "e5-instruct": embeddings.run_short(session, "e5-instruct", vector_input,
                                                embeddings.Short(*embeddings.E5_INSTRUCT), embeddings.INSTRUCTION,
                                                text_of)}
        session.commit()
    context.log("profiles.done", works=context.metric["works"])


def topic_model(context: JobContext) -> None:
    """The configured topic model over its range of settings and seeds, the chosen run marked. The params `text`,
    `method`, `clustering`, `embedding`, `settings` and `seeds` override the configuration for one run."""
    params = context.params
    model = grid.Model.configured(**{name: params.get(name, "") for name in ("text", "method", "clustering",
                                                                               "embedding")})
    settings = tuple(params["settings"]) if params.get("settings") else None
    seeds = tuple(params.get("seeds", grid.SEEDS))
    with Session(context.engine) as session:
        context.metric.update(grid.run(session, model, settings, seeds, context.check_cancel, context.log))
        session.commit()
    context.log("topics.done", **context.metric["chosen"])


def run_of(context: JobContext, session: Session) -> int:
    """The job's `run`, or the chosen run of the latest topic model."""
    run_id = context.params.get("run") or grid.latest_chosen(session)
    if run_id is None:
        raise ValueError("no topic model run yet: run the topics job first")
    return int(run_id)


def label_topics(context: JobContext) -> None:
    """Codes by size and Portuguese and English labels of the topics of `run`."""
    settings = client.primary("labels", think=True)
    with Session(context.engine) as session, httpx.Client(timeout=1800) as http:
        run_id = run_of(context, session)
        if publication.frozen_run(session, run_id):
            raise ValueError("the run is in a frozen snapshot: its labels are locked")

        def acceptable(content: str) -> bool:
            found = labels.parse(content)
            return found is not None and labels.acceptable(found)

        def ask(system: str, prompt: str, seed: int) -> client.Answer:
            context.check_cancel()
            last = seed == labels.ATTEMPTS - 1  # the fallback answers only after the primary model's seeds
            return client.ask(session, http, settings, system, prompt, labels.SCHEMA, seed,
                              valid=acceptable if last else None)[0]

        context.metric.update(labels.run(session, run_id, ask, settings.model))
        session.commit()
        client.release(http, settings)
    context.log("labels.done", run=run_id, invalid=len(context.metric["invalid"]))


def reassign_works(context: JobContext) -> None:
    """Every work of `run` reassigned from the labels by this execution's LLM, reasoning off: the labels' accuracy and
    kappa. With `labels_file` (written by `make results` in another execution, e.g.
    data/results/r1/labels-profile.json), the labels and topics are that execution's: the cross reassignment."""
    import json
    from pathlib import Path

    settings = client.primary("reassign", num_predict=64)
    with Session(context.engine) as session, httpx.Client(timeout=600) as http:
        if context.params.get("labels_file"):
            path = Path(context.params["labels_file"])
            given = json.loads(path.read_text(encoding="utf-8"))
            context.metric["cross"] = {"labels_file": str(path), "from_execution": given.get("execution"),
                                       "from_text": given.get("text"), "from_run": given["run_id"]}
        else:
            given = reassign.labels_of(session, run_of(context, session))
        total = len(given["members"])
        done = 0

        def ask(system: str, prompt: str, schema: dict) -> client.Answer:
            context.check_cancel()
            return client.ask(session, http, settings, system, prompt, schema, 0)[0]

        def on_work() -> None:
            nonlocal done
            done += 1
            context.progress(done / total)
            if done % 50 == 0:
                session.commit()

        context.metric.update(reassign.reassign(session, given, ask, on_work))
        context.metric["model"] = settings.model
        context.metric["provider"] = settings.provider
        session.commit()
        client.release(http, settings)
    context.log("reassign.done", run=given["run_id"], cross="cross" in context.metric,
                accuracy=round(context.metric["accuracy"], 3))


def facet_works(context: JobContext) -> None:
    """The facets of every work of `run`, from the profiles, and how they cut across its topics."""
    with Session(context.engine) as session:
        run_id = run_of(context, session)
        context.metric.update(facets.run(session, run_id))
        session.commit()
    context.log("facets.done", run=run_id, works=context.metric["works"])


def capes_lines(context: JobContext) -> None:
    """The research lines of the CAPES catalogue (`config/capes.yaml`) and the line of each work it lists."""
    with Session(context.engine) as session, httpx.Client(timeout=httpx.Timeout(120, read=600)) as http:
        context.metric.update(capes.run(session, http))
        session.commit()
    context.log("capes_lines.done", rows=context.metric["rows"],
                matched={p["program"]: p["matched"] for p in context.metric["programs"]})


def summaries_of(session: Session) -> dict[int, str]:
    """paper id -> the AI summary: the modeling text of the LLM profile written from the PDF."""
    return {paper: text for paper, text in session.execute(select(PaperProfile.paper_id, PaperProfile.text)
                                                           .where(PaperProfile.input == "pdf")).all() if text}


def assign_lines(context: JobContext) -> None:
    """The LLM's research line for each work the catalogue has no line for, in the programs marked to process. With
    `evaluate`, also the blind line of every work the catalogue has one for, measured against it (nothing stored);
    `text` is `abstract` (default) or `summary` (the AI summary in the abstract's place: evaluation only)."""
    settings = client.primary("lines", think=True)
    text = context.params.get("text", "abstract")
    if text not in ("abstract", "summary"):
        raise ValueError(f"text is abstract or summary, not {text!r}")
    evaluate = bool(context.params.get("evaluate")) or text == "summary"
    with Session(context.engine) as session, httpx.Client(timeout=1800) as http:
        programs = session.scalars(select(Program).where(Program.process_enabled).order_by(Program.id)).all()
        summaries = summaries_of(session) if text == "summary" else None

        def ask(system: str, prompt: str, schema: dict) -> client.Answer:
            context.check_cancel()
            return client.ask(session, http, settings, system, prompt, schema, 0, valid=client.is_json)[0]

        reports, evaluations = [], []
        for position, program in enumerate(programs):

            def on_work(done: int, total: int, position: int = position) -> None:
                context.progress((position + done / total) / len(programs))
                if done % 10 == 0:
                    session.commit()
                    context.log("lines.progress", done=done, of=total)

            if text == "abstract":
                reports.append(lines.run(session, program, ask, on_work))
                session.commit()
            if evaluate:
                evaluations.append(lines.evaluate(session, program, ask, summaries, on_work))
                session.commit()
        client.release(http, settings)
    context.metric["programs"] = reports
    if evaluate:
        context.metric["evaluation"] = evaluations
        for found in evaluations:
            context.log("lines.evaluated", program=found["program"], input=text, works=found["works"],
                        accuracy=round(found.get("accuracy", 0.0), 3), kappa=round(found.get("kappa", 0.0), 3))
    context.log("lines.done", asked=sum(r.get("asked", 0) for r in reports))


def openalex_api(client: httpx.Client) -> Api:
    key = get_settings().openalex_api_key
    return Api(client, key.get_secret_value() if key else None)


def openalex_taxonomy(context: JobContext) -> None:
    """OpenAlex's four levels of topics; fails when a level's rows differ from the API's count."""
    with Session(context.engine) as session, http_client() as client:
        api = openalex_api(client)
        counts = taxonomy.load(session, api)
        session.commit()
    context.metric.update({"levels": counts, "calls": api.calls, "cost_usd": round(api.spent, 4)})
    wrong = {level: c for level, c in counts.items() if c["loaded"] != c["api_count"]}
    if wrong:
        raise RuntimeError(f"taxonomy counts differ from the API: {wrong}")


def classify_inputs(session: Session, text: str) -> tuple[list[Paper], dict[int, str]]:
    """The program works the classifiers read and each one's text: the English abstract (`abstract`) or the AI
    summary (`summary`, the LLM profile of the PDF)."""
    if text not in ("abstract", "summary"):
        raise ValueError(f"text is abstract or summary, not {text!r}")
    papers = grid.program_works(session)
    found = {p.id: p.abstract_en for p in papers if p.abstract_en} if text == "abstract" else summaries_of(session)
    return [p for p in papers if found.get(p.id)], {k: v for k, v in found.items() if v}


def openalex_classify(context: JobContext) -> None:
    """OpenAlex topics of the program's works: OPENALEX_ROUTE `gpu` runs the local 8-bit classifier `runs` times (to
    check it repeats) and sends what it cannot classify to the API, unless `api_fallback` is false; `api` uses only
    the API. `text` is `abstract` (default, stored for the dashboard) or `summary` (the AI summary in the abstract's
    place; only in the result). The result keeps every work's topics of every run."""
    route = context.params.get("route", get_settings().openalex_route)
    runs = int(context.params.get("runs", 1)) if route == "gpu" else 1
    text = context.params.get("text", "abstract")
    fallback = bool(context.params.get("api_fallback", True))
    with Session(context.engine) as session, http_client() as client:
        papers, texts = classify_inputs(session, text)
        works = [(p.handle, " ".join(p.title.split()), texts[p.id]) for p in papers]
        api = openalex_api(client) if get_settings().openalex_api_key and (route == "api" or fallback) else None
        if route == "api" and api is None:
            raise ValueError("OPENALEX_ROUTE=api needs OPENALEX_API_KEY")
        local = classify.load() if route == "gpu" else None
        found_runs = []
        found: dict[str, tuple[str, classify.Scored]] = {}
        for number in range(runs):
            def on_batch(done: int, number: int = number) -> None:
                context.check_cancel()
                context.progress((number + done / len(works)) / runs)

            last = number == runs - 1  # the API is paid: only the run that is stored asks it
            found = classify.classify(session, works, local, api if last else None, on_batch=on_batch)
            found_runs.append({h: [source, topics] for h, (source, topics) in found.items()})
            context.log("openalex_classify.run", run=number, works=len(found))
        if text == "abstract":
            context.metric["stored_rows"] = classify.store(session, {p.handle: p.id for p in papers}, found)
        session.commit()
    context.metric.update({"route": route, "text": text, "api_fallback": fallback, "works": len(works),
                           "classified": len(found),
                           "sources": {s: sum(v[0] == s for v in found.values()) for s in ("local", "api")},
                           "api_calls": api.calls if api else 0, "cost_usd": round(api.spent, 4) if api else 0.0,
                           "runs": found_runs})


def openalex_match(context: JobContext) -> None:
    """The program works OpenAlex already indexes, by the criteria of `core/openalex/match.py`, and OpenAlex's own
    primary topic, topics and SDGs of each match; answers are cached, so a rerun pays nothing."""
    if not get_settings().openalex_api_key:
        raise ValueError("openalex_match needs OPENALEX_API_KEY")
    with Session(context.engine) as session, http_client() as client:
        api = openalex_api(client)
        papers = grid.program_works(session)

        def on_work(done: int, total: int) -> None:
            context.check_cancel()
            context.progress(done / total)
            if done % 25 == 0:
                session.commit()
                context.log("openalex_match.progress", done=done, of=total)

        context.metric.update(match.run(session, api, papers, on_work))
        session.commit()
    context.metric.update({"calls": api.calls, "cost_usd": round(api.spent, 4)})
    context.log("openalex_match.done", works=context.metric["works"], matched=context.metric["matched"])


def runs_of(context: JobContext, session: Session) -> list[int]:
    """The job's `runs`, else the runs later steps built on, else the chosen run of the latest topic model."""
    runs = context.params.get("runs") or sorted(grid.protected(session, list(session.scalars(select(ModelRun.id)))))
    return [int(r) for r in runs] or [run_of(context, session)]


def openalex_trends(context: JobContext) -> None:
    """World and Brazil yearly series for the OpenAlex footprint of every topic of the runs, and for the primary
    OpenAlex topic of every program work and its subfield."""
    with Session(context.engine) as session, http_client() as client:
        runs = runs_of(context, session)
        api = openalex_api(client)
        footprints = {str(r): trends.footprint(session, r) for r in runs}
        topics = sorted({t for f in footprints.values() for ts in f.values() for t in ts}
                        | set(trends.program_topics(session, [p.id for p in grid.program_works(session)])))
        totals = trends.fetch(session, api, topics)
        session.commit()
    context.metric.update({"runs": runs, "footprints": footprints, "topics": len(topics), "totals": totals,
                           "calls": api.calls, "cost_usd": round(api.spent, 4)})


def sdg_classify(context: JobContext) -> None:
    """The 17 SDG scores of every program work with a text, `runs` times, each run in its own process; the mean is
    kept. By default 3 runs on a GPU, whose kernels may differ between processes, and 1 on a CPU, where the runs repeat
    exactly. `text` is `abstract` (default: title and English abstract, stored for the dashboard) or `summary` (the
    AI summary in the abstract's place; only in the result). Every work's mean scores, consistency, coverage and
    diversity go to the result."""
    import numpy as np

    runs = int(context.params.get("runs", 3 if embeddings.device() == "cuda" else 1))
    text = context.params.get("text", "abstract")
    with Session(context.engine) as session:
        context.metric["goals"] = sdg.load_goals(session)
        papers = grid.program_works(session)
        with_text, found_texts = classify_inputs(session, text)
        if not with_text or runs < 1:
            raise ValueError(f"no program work with the {text} text, or `runs` below 1")
        texts = [sdg.work_text(" ".join(p.title.split()), found_texts[p.id]) for p in with_text]
        head = sdg.Head.load()
        found = []
        for number in range(runs):
            context.check_cancel()
            found.append(head.scores(sdg.embed_in_process(texts)))
            context.progress((number + 1) / runs)
            context.log("sdg.run", run=number, works=len(texts))
        mean = np.mean(found, axis=0)
        context.metric["scores"] = {p.handle: [round(float(v), 5) for v in row]
                                    for p, row in zip(with_text, mean, strict=True)}
        if text == "abstract":
            context.metric["stored_rows"] = sdg.store(session, {p.id: list(row) for p, row in zip(with_text, mean,
                                                                                                  strict=True)})
        session.commit()
    goal_sets = [sdg.tags(row) for row in mean]
    context.metric.update({
        "model_version": head.version, "text": text, "runs": runs, "works": len(papers), "with_text": len(with_text),
        "consistency": sdg.consistency(found),
        "coverage": {"with_text": len(with_text) / len(papers), "with_goal": sum(map(bool, goal_sets)) / len(papers),
                     "goals_per_work": sum(map(len, goal_sets)) / len(with_text) if with_text else 0.0,
                     "with_goal_at_0.5": sum(bool(sdg.tags(r, sdg.DASHBOARD_CUT)) for r in mean) / len(papers)},
        "diversity": sdg.diversity(goal_sets)})


def related_literature(context: JobContext) -> None:
    """The top 10 OpenAlex articles of every topic of the runs and of every program work, scored with `weights`
    (cosine, BM25, topic overlap), with the reason. API answers and the articles' vectors are kept."""

    a, b, c = (float(w) for w in context.params.get("weights") or literature.WEIGHTS)
    weights = (a, b, c)
    with Session(context.engine) as session, http_client() as client:
        runs = runs_of(context, session)
        api = openalex_api(client)
        papers = grid.program_works(session)
        vectors = literature.program_vectors(session, papers)
        topics = {r: literature.topic_queries(session, r, vectors) for r in runs}
        works = literature.work_queries(session, papers, vectors)
        queries = [q for qs in topics.values() for q in qs] + works

        def on_query(done: int, total: int) -> None:
            context.check_cancel()
            context.progress(0.8 * done / total)

        found = literature.collect(session, api, queries, on_query)
        pool = {i: c for f in found.values() for i, c in f.items()}
        model = literature.vector_model()
        candidate_vectors = literature.stored_vectors(session, list(pool), model)
        new = [i for i in pool if i not in candidate_vectors]

        def on_part(done: int, total: int) -> None:
            context.check_cancel()
            context.progress(0.8 + 0.15 * done / total)
            context.log("literature.encoded", done=done, of=total)

        encoded = literature.encode_missing(pool, candidate_vectors, literature.bge_encoder(), on_part) if new else 0
        literature.keep_vectors(session, {i: candidate_vectors[i] for i in new}, model)
        stored = 0
        program_of = {p.id: p.program_id for p in papers}
        for run_id in runs:
            literature.clear(session, run_id)
            program_id = session.get(ModelRun, run_id).program_id  # type: ignore[union-attr]
            own = [q for q in works if program_of.get(q.paper_id or 0) == program_id]
            for query in topics[run_id] + own:
                f = literature.features(query, found[query.key], candidate_vectors)
                stored += literature.store(session, run_id, query, found[query.key], f, weights)
        session.commit()
    context.metric.update({
        "runs": runs, "weights": list(weights), "stored": stored, "candidates": len(pool), "encoded": encoded,
        "calls": api.calls, "cost_usd": round(api.spent, 4),
        "topics": {q.key: {"candidates": len(found[q.key]),
                           "by_source": dict(Counter(s for c in found[q.key].values() for s in c.sources))}
                   for qs in topics.values() for q in qs},
        "works": {"queries": len(works), "candidates_min": min((len(found[q.key]) for q in works), default=0),
                  "candidates_mean": round(sum(len(found[q.key]) for q in works) / max(len(works), 1), 1)}})


def similar_works(context: JobContext) -> None:
    """The 5 most similar works of each work and the 2D map of `run`."""
    with Session(context.engine) as session:
        run_id = run_of(context, session)
        if publication.frozen_run(session, run_id):
            raise ValueError("the run is in a frozen snapshot: its map is locked")
        context.metric.update(similar.run(session, run_id))
        session.commit()


def publish_run(context: JobContext) -> None:
    """Copies `run` of `program_id` into `pub` as a new snapshot and makes it live."""
    with Session(context.engine) as session:
        snapshot = publication.publish(session, int(context.params["program_id"]), run_of(context, session))
        session.commit()
        context.metric.update({"snapshot": snapshot.id, "version": snapshot.version,
                               "counts": snapshot.manifest["counts"]})


HANDLERS: dict[str, Handler] = {"harvest": harvest, "web_check": web_check, "clean": clean_records,
                                "extract": extract_texts, "tokens": count_tokens, "embed": embed,
                                "profiles": llm_profiles, "topics": topic_model, "labels": label_topics,
                                "reassign": reassign_works, "facets": facet_works,
                                "capes_lines": capes_lines, "lines": assign_lines,
                                "openalex_taxonomy": openalex_taxonomy, "openalex_classify": openalex_classify,
                                "openalex_match": openalex_match,
                                "openalex_trends": openalex_trends, "sdg": sdg_classify,
                                "literature": related_literature, "similar": similar_works,
                                "publish": publish_run}
