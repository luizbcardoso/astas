"""config/programs.yaml copied into work.program."""
from core.data.programs import by_collection, sync_programs


def test_only_programs_marked_validated_skip_the_neutral_notice(db):
    sync_programs(db)
    validated = {p.slug: p.is_validated for p in by_collection(db).values()}
    assert validated["ppgnano"] is True and not any(v for slug, v in validated.items() if slug != "ppgnano")
