"""Offline rehearsal only. No DB access, file writes or account creation."""
from collections import Counter
from copy import deepcopy

SOURCE = "ueyiqauadzsghsvwchhj"
KINDS = {"training_logs": "id", "event_attendance": "event_id",
         "reflection_records_052": "id"}


def pair(team, athlete):
    if not all(isinstance(x, str) and x.strip() for x in (team, athlete)):
        raise ValueError("Missing team or athlete ID")
    return team, athlete


def rehearse(project, records, verified_links, previous):
    """Copy complete record snapshots into a separate private history in memory.

    Links are independently verified (source team/athlete, target team/athlete)
    pairs. Never infer identity from names, emails or matching UUIDs.
    """
    if project != SOURCE:
        raise ValueError("Unexpected source project")
    links = [(pair(*src), pair(*dst)) for src, dst in verified_links]
    sources = Counter(src for src, dst in links)
    targets = Counter(dst for src, dst in links)
    mapping = {src: dst for src, dst in links if sources[src] == targets[dst] == 1}
    # A partial rerun must not reassign a previous student or merge two histories.
    for key, entry in previous.items():
        if key[0] != project:
            raise ValueError("Unexpected history project")
        src, dst = key[1:3], entry["owner"]
        if src in mapping and mapping[src] != dst:
            del mapping[src]
    owners = {dst: src for src, dst in mapping.items()}
    for key, entry in previous.items():
        src = owners.get(entry["owner"])
        if src and src != key[1:3]:
            mapping.pop(src, None)
    history = deepcopy(previous)
    held = {}
    seen = set()
    for kind, row in records:
        src = pair(row["team_id"], row["athlete_id"])
        record_id = row[KINDS[kind]]
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("Missing source record ID")
        key = (project, *src, kind, record_id)
        if key in seen:
            raise ValueError("Duplicate source record")
        seen.add(key)
        if src not in mapping:
            held[key] = "unverified_or_ambiguous"
            continue
        snapshot = {"owner": mapping[src], "source_record": deepcopy(row)}
        if key in history and history[key] != snapshot:
            held[key] = "changed_record_or_owner"
            continue
        history[key] = snapshot
    return history, held
