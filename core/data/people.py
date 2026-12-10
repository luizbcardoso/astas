"""One spelling per person.

Three levels from safest to most constrained: spelling; particles and middle-name order; omitted middle names
when exactly one longer form fits. Near misses are merged only when the thesis text prints the other spelling and
never the given one; the rest, and short forms that fit several people, go to review.
"""
import difflib
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from core.data.clean import PARTICLES, Audit, fold

NAME_FIELDS = ("authors", "supervisors", "co_supervisors", "referees")
# record, given spelling, other spelling -> "typo" | "as_given" | "both" | "not_found" | "no_text"
Evidence = Callable[[dict[str, Any], str, str], str]


@dataclass
class People:
    spellings: int = 0
    unified_people: int = 0
    groups_by_level: dict[str, int] = field(default_factory=dict)
    ambiguous: list[dict[str, Any]] = field(default_factory=list)
    near_misses: list[dict[str, Any]] = field(default_factory=list)
    typo_review: list[dict[str, Any]] = field(default_factory=list)
    canonical: dict[str, str] = field(default_factory=dict)

    @property
    def people(self) -> int:
        return len(set(self.canonical.values()))


def name_words(name: str) -> list[str]:
    return [word for word in fold(name).split() if word not in PARTICLES]


def person_key(name: str) -> str:
    """First and last name in place, middle names as a set, particles ignored."""
    words = name_words(name)
    if len(words) < 2:
        return " ".join(words)
    return " ".join([words[0], words[-1], *sorted(set(words[1:-1]))])


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, fold(a), fold(b), autojunk=False).ratio()


def replace_names(records: list[dict[str, Any]], mapping: dict[str, str]) -> None:
    for record in records:
        for name_field in NAME_FIELDS:
            names: list[str] = []
            for name in record[name_field]:
                target = mapping.get(name, name)
                if target not in names:
                    names.append(target)
            record[name_field] = names


def unify(records: list[dict[str, Any]], result: People) -> None:
    count: Counter = Counter()
    last_modified: dict[str, str] = {}
    for record in records:
        for name_field in NAME_FIELDS:
            for name in record[name_field]:
                count[name] += 1
                last_modified[name] = max(last_modified.get(name, ""), record["last_modified"])
    result.spellings = len(count)

    names_by_key: dict[str, list[str]] = defaultdict(list)
    for name in count:
        names_by_key[person_key(name)].append(name)
    words_of = {key: set(key.split()) for key in names_by_key}

    def first_last(key: str) -> tuple[str, str | None]:
        words = key.split()
        return words[0], words[1] if len(words) > 1 else None

    longer: dict[str, str] = {}
    for key in names_by_key:
        if len(words_of[key]) < 2:
            continue
        candidates = [other for other in names_by_key
                      if other != key and words_of[key] < words_of[other] and first_last(other) == first_last(key)]
        if not candidates:
            continue
        most_complete = [c for c in candidates if not any(words_of[c] < words_of[o] for o in candidates)]
        if len(most_complete) == 1:
            longer[key] = most_complete[0]
        else:
            result.ambiguous.append({"short": names_by_key[key], "fits": [names_by_key[c] for c in most_complete]})

    def resolve(key: str) -> str:
        while key in longer:
            key = longer[key]
        return key

    groups: dict[str, list[str]] = defaultdict(list)
    for key, names in names_by_key.items():
        groups[resolve(key)].extend(names)

    levels: Counter = Counter()
    for names in groups.values():
        ranked = sorted(names, key=lambda n: (len(name_words(n)), count[n], last_modified[n]), reverse=True)
        for name in names:
            result.canonical[name] = ranked[0]
        if len(names) > 1:
            if len({fold(n) for n in names}) == 1:
                levels["spelling"] += 1
            elif len({person_key(n) for n in names}) == 1:
                levels["particles_order"] += 1
            else:
                levels["omitted_middle"] += 1
    result.groups_by_level = dict(levels)
    result.unified_people = len(groups)
    replace_names(records, result.canonical)


def near_misses(records: list[dict[str, Any]]) -> list[tuple[float, str, str]]:
    """Same last name and folded similarity ≥ 0.9, or one first name a prefix of the other."""
    names = sorted({name for record in records for f in NAME_FIELDS for name in record[f]})
    by_last: dict[str, list[str]] = defaultdict(list)
    for name in names:
        words = name_words(name)
        if words:
            by_last[words[-1]].append(name)
    found = []
    for group in by_last.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                first_a, first_b = name_words(a)[0], name_words(b)[0]
                prefix = first_a != first_b and (first_a.startswith(first_b) or first_b.startswith(first_a))
                score = similarity(a, b)
                if score >= 0.9 or prefix:
                    found.append((round(score, 2), a, b))
    return sorted(found, reverse=True)


def distinguishing_hits(tokens: list[str], name: str, other: str) -> int:
    """Times the word that tells the two spellings apart appears within 3 words of another word of the name."""
    own = set(name_words(name))
    distinct = own - set(name_words(other))
    shared = own - distinct
    return sum(1 for i, token in enumerate(tokens)
               if token in distinct and any(word in shared for word in tokens[max(0, i - 3):i + 4]))


def pdf_evidence(tokens: list[str] | None, given: str, other: str) -> str:
    if tokens is None:
        return "no_text"
    given_hits, other_hits = distinguishing_hits(tokens, given, other), distinguishing_hits(tokens, other, given)
    if other_hits and not given_hits:
        return "typo"
    if given_hits and not other_hits:
        return "as_given"
    return "both" if given_hits and other_hits else "not_found"


def leads_to(mapping: dict[str, str], start: str, end: str) -> bool:
    """Whether following `mapping` from `start` reaches `end`; a merge that would close a cycle is not made."""
    while start in mapping:
        start = mapping[start]
        if start == end:
            return True
    return start == end


def review_typos(records: list[dict[str, Any]], result: People, evidence: Evidence,
                 tede_shows: Callable[[dict[str, Any], str, str], bool], audit: Audit) -> None:
    """Merge X → Y only if a record of X prints Y and none prints X (or both); otherwise keep and report."""
    by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        for name_field in NAME_FIELDS:
            for name in record[name_field]:
                by_name[name].append(record)
    typo_map: dict[str, str] = {}
    for score, a, b in near_misses(records):
        result.near_misses.append({"similarity": score, "a": a, "b": b})
        given, other = (a, b) if len(by_name[a]) <= len(by_name[b]) else (b, a)
        found = [evidence(record, given, other) for record in by_name[given]]
        shown = [tede_shows(record, given, other) for record in by_name[given]]
        confirmed = "typo" in found and "as_given" not in found and "both" not in found \
            and not leads_to(typo_map, other, given)
        if confirmed:
            typo_map[given] = other
            audit.add("name_typo", by_name[given][0]["handle"], given=given, other=other)
        result.typo_review.append({
            "given": given, "other": other, "records": len(found), "decision": "merge" if confirmed else "keep",
            **{f"pdf_{kind}": found.count(kind) for kind in ("typo", "as_given", "both", "not_found", "no_text")},
            "tede_shows_given": sum(shown),
        })

    def resolve(name: str) -> str:
        while name in typo_map:
            name = typo_map[name]
        return name

    replace_names(records, {name: resolve(name) for name in typo_map})
    for name in result.canonical:
        result.canonical[name] = resolve(result.canonical[name])


def suspect_authors(records: list[dict[str, Any]], audit: Audit) -> set[str]:
    """An author ≥ 0.9 similar to one of the record's supervisors: the author field holds the supervisor."""
    flagged = set()
    for record in records:
        for author in record["authors"]:
            for supervisor in record["supervisors"] + record["co_supervisors"]:
                if similarity(author, supervisor) >= 0.9:
                    flagged.add(record["handle"])
                    audit.add("author_is_supervisor", record["handle"], author=author, supervisor=supervisor)
    return flagged
