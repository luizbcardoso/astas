import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from api.main import app
from core.db.models import ActiveSnapshot, PubProgram, PubSnapshot, SurveyLink

PUBLISHED = datetime(2026, 12, 1, tzinfo=UTC)
NANO = {"id": 1, "collection": "280", "slug": "ppgnano", "acronym": "PPGNano",
        "name": {"pt": "Programa de Pós-Graduação em Nanociências", "en": "Graduate Program in Nanosciences"},
        "is_validated": True}
EHL = {"id": 5, "collection": "451", "slug": "ppgehl", "acronym": "PPGEHL",
       "name": {"pt": "Mestrado Acadêmico em Ensino de Humanidades e Linguagens"}}


@pytest.fixture
def client(db):
    db.add_all([
        PubSnapshot(id=10, program_id=1, version=1, published_at=PUBLISHED),
        PubSnapshot(id=11, program_id=1, version=2, published_at=PUBLISHED),
        PubSnapshot(id=20, program_id=5, version=1, published_at=PUBLISHED),
    ])
    db.flush()
    db.add_all([
        PubProgram(snapshot_id=10, **NANO),
        PubProgram(snapshot_id=11, **NANO),
        PubProgram(snapshot_id=20, **EHL),
        ActiveSnapshot(program_id=1, snapshot_id=11),
    ])
    db.commit()
    return TestClient(app, base_url="https://testserver")


def test_list_shows_only_live_programs(client):
    response = client.get("/api/public/programs")
    assert response.status_code == 200
    assert response.json() == [{"slug": "ppgnano", "acronym": "PPGNano", "name": NANO["name"],
                                "is_validated": True, "logo": None, "version": 2, "works": 0}]
    assert "set-cookie" not in response.headers
    assert response.headers["cache-control"] == "no-cache"


def test_program_by_slug(client):
    body = client.get("/api/public/programs/ppgnano").json()
    assert body["acronym"] == "PPGNano" and body["version"] == 2
    assert body["name"]["pt"] == "Programa de Pós-Graduação em Nanociências"


def test_survey_link_is_served_and_changes_the_etag(client, db):
    first = client.get("/api/public/programs/ppgnano")
    assert first.json()["survey_url"] is None
    db.add(SurveyLink(program_id=1, url="https://forms.example/astas"))
    db.commit()
    after = client.get("/api/public/programs/ppgnano", headers={"If-None-Match": first.headers["etag"]})
    assert after.status_code == 200 and after.json()["survey_url"] == "https://forms.example/astas"
    assert "survey_url" not in client.get("/api/public/programs").json()[0]


def test_unknown_or_unpublished_slug_is_404(client):
    for slug in ("ppgxyz", "ppgehl"):
        response = client.get(f"/api/public/programs/{slug}")
        assert response.status_code == 404
        assert response.json() == {"detail": "program_not_found"}


def test_rollback_is_seen_at_once_through_the_etag(client, db):
    for path in ("/api/public/programs", "/api/public/programs/ppgnano"):
        first = client.get(path)
        assert client.get(path, headers={"If-None-Match": first.headers["etag"]}).status_code == 304
    before = client.get("/api/public/programs/ppgnano").headers["etag"]
    db.execute(update(ActiveSnapshot).where(ActiveSnapshot.program_id == 1).values(snapshot_id=10))
    db.commit()
    after = client.get("/api/public/programs/ppgnano", headers={"If-None-Match": before})
    assert after.status_code == 200 and after.json()["version"] == 1
    assert after.headers["etag"] != before


def test_two_live_programs_with_one_slug_do_not_fail(client, db, capsys):
    db.add(PubSnapshot(id=30, program_id=7, version=1, published_at=PUBLISHED))
    db.flush()
    db.add(PubProgram(snapshot_id=30, **{**EHL, "id": 7, "collection": "999", "slug": "ppgnano", "acronym": "PPGX"}))
    db.add(ActiveSnapshot(program_id=7, snapshot_id=30))
    db.commit()
    one = client.get("/api/public/programs/ppgnano")
    assert one.status_code == 200 and one.json()["acronym"] == "PPGX"
    listed = [program["slug"] for program in client.get("/api/public/programs").json()]
    assert listed == ["ppgnano"]
    assert '"action": "public.slug_conflict"' in capsys.readouterr().out


def test_public_logs_are_anonymous(client, capsys):
    client.get("/api/public/programs", headers={"User-Agent": "probe-agent", "X-Forwarded-For": "203.0.113.9"})
    client.get("/api/public/programs/ppgxyz")
    records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    actions = [(record["action"], record["metric"]) for record in records]
    assert actions == [("public.programs", {"programs": 1}), ("public.program", {"found": 0})]
    assert all(set(record) == {"time", "action", "metric", "seconds"} for record in records)
    joined = " ".join(json.dumps(record) for record in records)
    assert "203.0.113.9" not in joined and "probe-agent" not in joined and "ppgxyz" not in joined


def test_public_routes_ignore_admin_sessions(client):
    anonymous = {path: client.get(path) for path in ("/api/public/programs", "/api/public/programs/ppgnano")}
    client.cookies.set("__Host-astas_session", "anything")
    for path, expected in anonymous.items():
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == expected.json()
        assert response.headers["etag"] == expected.headers["etag"]
        assert "set-cookie" not in response.headers
