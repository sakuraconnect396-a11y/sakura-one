"""Assemble the reviewed 0.35 inputs into one atomic SQL transaction."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = (
    "training_customization", "training_metric_values", "save_training_diary",
    "training_metric_totals", "training_metric_series", "edit_training_diary",
    "diary_retry", "metric_event_scope", "metric_scope_enforcement",
)
DRAFTS = (
    "training_diary_scores", "athlete_competition_category", "team_locations",
    "training_diary_venue", "training_ranking_preferences", "shared_distance_ranking",
    "makeup_requests_schema", "makeup_request_submit", "makeup_request_decide",
    "training_log_corrections", "protect_historical_competition_rankings",
    "parent_withdrawn_records",
)


def migration_body(path):
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    active = [i for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("--")]
    if not active or lines[active[0]].strip().lower() != "begin;" or lines[active[-1]].strip().lower() != "commit;":
        raise ValueError(f"Unexpected transaction wrapper: {path}")
    body = lines[active[0] + 1 : active[-1]]
    if any(re.fullmatch(r"\s*(begin|commit|rollback);\s*", line, re.I) for line in body):
        raise ValueError(f"Unexpected nested transaction marker: {path}")
    return "".join(body)


if __name__ == "__main__":
    paths = [
        ROOT / "supabase/migrations" / f"20261211{i:04d}_{name}.sql"
        for i, name in enumerate(MIGRATIONS, 1)
    ] + [ROOT / "drafts" / f"{name}.sql" for name in DRAFTS]
    chunks = [f"-- {path.relative_to(ROOT)}\n{migration_body(path)}" for path in paths]
    print("BEGIN;\nSET LOCAL lock_timeout = '5s';\n")
    print("\n".join(chunks))
    print("COMMIT;")
