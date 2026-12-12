"""Build the reviewed schema for a fresh private beta project."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = (
    "training_diary_environment",
    "season_schedule_037",
    "athlete_development_038",
    "training_management_039",
    "staff_dashboard_040",
)


def body(sql):
    lines = sql.splitlines()
    first = next(i for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("--"))
    last = max(i for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("--"))
    if lines[first].strip().lower() != "begin;" or lines[last].strip().lower() != "commit;":
        raise ValueError("Expected a transaction wrapper")
    return "\n".join(lines[first + 1 : last])


v035 = subprocess.check_output([sys.executable, str(ROOT / "tests/build_release_035_sql.py")], text=True)
print("begin;")
print(body((ROOT / "supabase/beta/baseline.sql").read_text()))
print("set local check_function_bodies = on;")
print(body(v035))
for migration in DRAFTS:
    print(body((ROOT / "drafts" / f"{migration}.sql").read_text()))
print("commit;")
