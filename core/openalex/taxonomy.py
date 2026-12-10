"""OpenAlex's Domain > Field > Subfield > Topic hierarchy (https://docs.openalex.org/api-entities/topics)
loaded into `openalex_topic`, one table with `parent_id`."""
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core.db.models import OpenAlexTopic
from core.openalex.api import Api, short

LEVELS = (("domains", "domain", None), ("fields", "field", "domain"), ("subfields", "subfield", "field"),
          ("topics", "topic", "subfield"))


def load(session: Session, api: Api) -> dict[str, dict[str, int]]:
    """Upserts every level, parents first; returns, per level, the rows read and the API's own count."""
    counts = {}
    for path, level, parent in LEVELS:
        select = ",".join(["id", "display_name", *([parent] if parent else [])])
        expected = api.get(path, {"per_page": 1, "select": "id"})["meta"]["count"]
        rows = list({short(item["id"]): {"id": short(item["id"]), "level": level, "name": item["display_name"],
                                         "parent_id": short(item[parent]["id"]) if parent else None}
                     for item in api.every(path, {"select": select})}.values())  # a row twice breaks the upsert
        for start in range(0, len(rows), 1000):
            statement = insert(OpenAlexTopic).values(rows[start:start + 1000])
            session.execute(statement.on_conflict_do_update(
                index_elements=[OpenAlexTopic.id],
                set_={"level": statement.excluded.level, "name": statement.excluded.name,
                      "parent_id": statement.excluded.parent_id}))
        session.flush()
        counts[level] = {"loaded": len(rows), "api_count": expected}
    return counts
