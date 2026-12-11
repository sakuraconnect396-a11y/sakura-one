#!/bin/sh
set -eu

test_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python "$test_dir/training_planner_browser.py"
sh "$test_dir/postgres/run_training_postgrest.sh"
sh "$test_dir/auth/run_recovery_mail.sh"
