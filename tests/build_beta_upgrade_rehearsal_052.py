#!/usr/bin/env python3
"""Emit a rollback-only, isolated 0.40 → 0.52 rehearsal. Never connects to a DB."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = (
    "diary_pre_fatigue_v1", "attendance_history_v1", "organization_finance_041", "club_membership_042", "club_analytics_043",
    "club_inventory_044", "staff_operations_045", "annual_reports_046",
    "school_activity_047", "competitive_team_report_048", "trip_plans_049",
    "training_venue_ranking_052", "invite_expiry_v1", "fee_confirmation_guard_052",
    *(f"reflection_{part}_052" for part in (
        "storage", "read", "sharing", "revision", "validation", "summary_settings",
        "write_internal", "parent_consent", "privacy", "feedback", "read_rpc",
        "application", "live_summary", "deadlines", "assignments",
    )),
    "team_notes_052", "team_polls_052", "team_messages_052", "chat_scoped_dispatch_v1",
    "chat_legacy_cutover_state_v1", "chat_team_readonly_v1",
)
TX_LINE = re.compile(r"^\s*(begin|commit|rollback);\s*(?:--.*)?$", re.IGNORECASE)


def selected_sql(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    significant = [i for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("--")]
    if not significant:
        raise ValueError(f"No SQL in {path.name}")
    wrappers = [(i, match.group(1).lower()) for i, line in enumerate(lines) if (match := TX_LINE.fullmatch(line))]
    if wrappers != [(significant[0], "begin"), (significant[-1], "commit")]:
        raise ValueError(f"Unexpected transaction controls in {path.name}")
    if any(line.lstrip().startswith("\\") for line in lines):
        raise ValueError(f"Unexpected psql meta command in {path.name}")
    return "\n".join(line for i, line in enumerate(lines) if i not in (significant[0], significant[-1]))


def build(fault=False):
    gate = (ROOT/"scripts/check_beta_schema_052.sql").read_text(encoding="utf-8").strip().removesuffix(";")
    access = (ROOT/"scripts/check_beta_access_052.sql").read_text(encoding="utf-8").strip().removesuffix(";")
    def check(state, sql, column):
        return f"""do $rehearse$
declare status jsonb;
begin
 select x.{column} into status from (
{sql}
 ) x;
 if status->>'state' is distinct from '{state}' then
  raise exception 'Unexpected beta rehearsal schema state: %',status;
 end if;
end
$rehearse$;"""
    yield "begin;\nset local lock_timeout = '5s';\nset local statement_timeout = '30s';"
    yield """do $rehearse$
begin
 if current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
    or current_database()<>'upgraded_restore' then
  raise exception 'This rehearsal requires a disposable database fixture';
 end if;
end
$rehearse$;"""
    yield check("baseline_040", gate, "schema_gate")
    for name in DRAFTS:
        yield f"-- {name}"
        yield selected_sql(ROOT/"drafts"/f"{name}.sql")
    yield check("candidate_markers_present", gate, "schema_gate")
    yield check("candidate_access_expected", access, "access_gate")
    yield (ROOT/"tests/recovery_beta_invite_access.sql").read_text(encoding="utf-8").rstrip()
    yield (ROOT/"tests/recovery_v1_fee_rehearsal.sql").read_text(encoding="utf-8").rstrip()
    if fault:
        yield "do $$begin raise exception 'EXPECTED_BETA_UPGRADE_FAILURE'; end$$;"
    yield "rollback;"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", action="store_true", help="Inject a failure after all upgrade SQL.")
    print("\n\n".join(build(parser.parse_args().fault)))
