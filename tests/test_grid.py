"""The search over settings and seeds: runs stored with their measures, the chosen run marked, kept runs reused."""
from sqlalchemy import func, select

from core.data.programs import by_collection, sync_programs
from core.db.models import Embedding, Metric, ModelRun, Paper, PaperProfile, PaperTopic, Topic
from core.model import grid

SILVER = "Silver nanoparticles showed antimicrobial activity against bacteria in wound dressings."
OIL = "Essential oil nanoemulsions reduced the biofilm of Candida yeasts in vitro."


def works(db, profiles=10, total=12):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    for i in range(total):
        text = SILVER if i % 2 else OIL
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{i}", oai_identifier=f"oai:x:{i}", title="T",
                      abstract_en=f"{text} Study {i}.", keywords_en=[])
        db.add(paper)
        db.flush()
        if i < profiles:
            db.add(PaperProfile(paper_id=paper.id, provider="ollama", model="qwen3:14b", text=text))
            db.add(Embedding(paper_id=paper.id, model="e5-instruct", input="profile",
                             vector=[1.0, 0.0] if i % 2 else [0.0, 1.0]))
        db.add(Embedding(paper_id=paper.id, model="specter2", input="abstract",
                         vector=[1.0, 0.1] if i % 2 else [0.1, 1.0]))
    db.flush()


def test_runs_are_stored_with_measures_and_the_medoid_of_the_best_setting_is_chosen(db):
    works(db)
    report = grid.run(db, grid.Model("abstract", "nmf", "kmeans", "e5-instruct"), settings=(2, 3), seeds=(0, 1))
    runs = db.scalars(select(ModelRun)).all()
    assert len(runs) == 4 and report["works"] == 12
    assert [run.params["chosen"] for run in runs].count(True) == 1
    chosen = db.get(ModelRun, report["chosen"]["run"])
    assert chosen.params["setting"] == report["chosen"]["setting"] and grid.latest_chosen(db) == chosen.id
    first = report["settings"][0]
    assert first["coverage"] == 1 and first["stability"] == 1 and first["silhouette_all"] > 0.5
    assert db.scalar(select(func.count()).select_from(Metric).where(Metric.name == "coverage")) == 4
    assert all(len(topic.terms) > 0 for topic in db.scalars(select(Topic)))


def test_bertopic_reads_the_profile_vectors_and_counts_works_without_one_as_left_out(db):
    works(db)
    report = grid.run(db, grid.Model.configured(), settings=(2,), seeds=(0,))
    assert report["model"] == {"text": "profile", "method": "bertopic", "clustering": "kmeans",
                               "embedding": "e5-instruct"}
    assert report["works"] == 10 and report["settings"][0]["coverage"] == 10 / 12
    assert db.scalar(select(func.count()).select_from(PaperTopic)) == 10


def test_a_new_search_replaces_the_old_runs_but_keeps_a_labelled_one(db):
    works(db)
    model = grid.Model("abstract", "nmf", "kmeans", "e5-instruct")
    first = grid.run(db, model, settings=(2,), seeds=(0, 1))
    labelled = first["chosen"]["run"]
    for topic in db.scalars(select(Topic).where(Topic.run_id == labelled)):
        topic.label = {"en": "kept", "pt": "mantido", "source": "edited"}
    db.flush()
    again = grid.run(db, model, settings=(2,), seeds=(0, 1))
    assert again["kept_runs"] == [labelled] and again["reproduced"] == {str(labelled): True}
    assert db.scalar(select(func.count()).select_from(ModelRun)) == 2
    assert db.scalar(select(func.count()).select_from(Metric).where(Metric.run_id == labelled,
                                                                     Metric.name == "coverage")) == 1
    grid.run(db, grid.Model("abstract", "lda", "kmeans", "e5-instruct"), settings=(2,), seeds=(0,))
    assert db.scalar(select(func.count()).select_from(ModelRun)) == 3


def test_the_rule_prefers_coherence_among_diverse_settings():
    settings = [{"setting": 5, "diversity": 0.9, "effective_topics": 5, "npmi": 0.05},
                {"setting": 10, "diversity": 0.8, "effective_topics": 9, "npmi": 0.10},
                {"setting": 30, "diversity": 0.6, "effective_topics": 25, "npmi": 0.30}]
    assert grid.choose(settings)[0]["setting"] == 10
    assert grid.choose([{**s, "effective_topics": 3} for s in settings])[0]["setting"] == 5


def test_the_metadata_text_keeps_the_works_without_an_english_abstract(db):
    works(db, profiles=0)
    portuguese = db.scalars(select(Paper).where(Paper.handle == "UFN-BDTD/0")).one()
    portuguese.abstract_en, portuguese.abstract_pt = None, "Nanoemulsões de óleos essenciais reduziram o biofilme."
    for paper in db.scalars(select(Paper)):
        db.add(Embedding(paper_id=paper.id, model="e5-instruct", input="metadata",
                         vector=[1.0, 0.0] if paper.abstract_en and SILVER in paper.abstract_en else [0.0, 1.0]))
    db.flush()
    report = grid.run(db, grid.Model("metadata", "bertopic", "kmeans", "e5-instruct"), settings=(2,), seeds=(0,))
    assert report["works"] == 12 and report["settings"][0]["coverage"] == 1
    abstract_only = grid.build_text(db, grid.Model("abstract", "nmf", "kmeans", "e5-instruct"),
                                    grid.program_works(db))
    assert len(abstract_only.handles) == 11


def test_the_profile_texts_are_kept_apart_by_input(db):
    works(db, profiles=12)
    for profile in db.scalars(select(PaperProfile)):
        db.add(PaperProfile(paper_id=profile.paper_id, input="metadata", provider="ollama", model="qwen3:14b",
                            text="metadata only"))
    db.flush()
    papers = grid.program_works(db)
    assert set(grid.texts_of(db, "profile", papers).values()) == {SILVER, OIL}
    assert set(grid.texts_of(db, "profile_metadata", papers).values()) == {"metadata only"}
