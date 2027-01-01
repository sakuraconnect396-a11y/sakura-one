"""Run synthetic SQL only in disposable PGlite databases."""
from pathlib import Path
import os, re, subprocess, json

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)


def run(name, parts):
    subprocess.run(['node', 'tests/reflection-052/isolated-315.mjs'],
                   input=json.dumps(parts), text=True, check=True)
    print('PASS',name,flush=True)


if __name__ == '__main__':
    run('dual-source', [Path('tests/dual_source_315.sql').read_text()])
    def read(file):
        return Path(file).read_text()
    suite = read('tests/verify_v1_local.sh').split('sql_suite diary diary_fixture',1)[1].split('\n\n',1)[0]
    files = re.findall(r'[\w/.-]+\.sql', suite)
    assert len(files)==14 and files[-1]=='tests/correction_checks.sql'
    run('coach corrections', [read(file) for file in files])
    fixture = re.sub(r'^\\ir (.*)$',lambda m:read('tests/'+m[1]),read('tests/joint_fixture_269.sql'),flags=re.M)
    fixture = re.sub('^create function public.register_event_athletes.*$', '', fixture,flags=re.M)
    compat = read('tests/calendar_314_compat.sh').split("sql <<'SQL'\n",1)[1].split('\nSQL\n',1)[0]
    compat = re.sub(r'^\\i (.*)$',lambda m:read(m[1]),compat,flags=re.M)
    trip = re.search(r'create function private.trip_event_available_049.*?grant execute on function private.trip_event_available_049.*?;',read('drafts/trip_plans_049.sql'),re.S)[0]
    candidate = subprocess.check_output(['python3','scripts/calendar_314_review.py'],text=True)
    seed = read('tests/calendar_314.sql').split('set role authenticated',1)[0]
    checks = read('tests/calendar_314_compat.sql')
    run('joint + coach week', [fixture,compat,trip,'set sakura.isolated_joint_test=yes;',candidate,seed,
        checks.split('-- Save actual')[0],
        'alter table practice_week_090 add primary key(team_id,athlete_id), add course text default \'free\', add revision uuid default gen_random_uuid();',
        read('drafts/coach_practice_week_254_review.sql'),
        """set role authenticated;
        select save_coach_practice_week_v1(uid314(1),uid314(7),'free',127,
          (get_coach_practice_week_v1(uid314(1),uid314(7))->'plan'->>'revision')::uuid,uid314(300));""",
        checks.split('to stdout\n',1)[1]])
