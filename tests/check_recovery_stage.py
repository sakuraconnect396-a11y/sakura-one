"""Validate catalog-only preflight output at each isolated restore boundary."""
import json
import sys

health = {
    'public.health_access_history_040',
    'public.read_health_040(uuid,uuid,date,date,text[])',
    'public.staff_permissions_040',
}
training = {
    'public.team_locations',
    'public.training_logs.environment',
    'public.training_logs.location_id',
    'public.training_logs.session_kind',
}
missing = {
    'legacy': health | training | {'public.athletes.competition_category'},
    '035': health | {'public.training_logs.environment', 'public.training_logs.session_kind'},
    '039': health,
    '040': set(),
    '052': set(),
}

stage = sys.argv[1]
report = json.load(sys.stdin)
expected = missing[stage]
state = 'base_missing_or_unprotected' if expected else (
    'baseline_040' if stage == '040' else 'candidate_markers_present'
)
if (report['state'] != state or sorted(report['missingBase']) != sorted(expected)
        or len(report['missingCandidate']) != (0 if stage == '052' else 24)):
    sys.exit(f'Unexpected schema at {stage}: {report}')
print(f'PASS {stage}: {len(expected)} missing prerequisites, {state}')
