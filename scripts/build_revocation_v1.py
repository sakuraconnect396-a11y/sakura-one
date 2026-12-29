"""Render a single reviewable PostgreSQL transaction. No DB or network client."""
import argparse
import re
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'drafts'
S = D / 'revocation_v1'
CATALOG = (S / 'catalog.sql').read_text().strip()
PINS = {
    'legacy': '6e2043d2a5c78e950f3cae3f17e4b1157742484c4c818c29907c05b60188bb1e',
    'beta': '793b9bd8c023651cba4bfe6d17c76ef7176d12e5ac032b1d8d20f16e7514a99e',
}


def fragment(name):
    # Only the uninstalled #115 candidates, never a historical migration.
    sql = (D / ('v1_' + name + '.sql')).read_text()
    if sql.count('\nbegin;') != 1 or sql.count('\ncommit;') != 1 or not sql.endswith('commit;\n'):
        raise ValueError(name)
    return sql.split('\nbegin;', 1)[1].removesuffix('commit;\n')


def start(target, pin):
    legacy = target == 'legacy'
    locks = 'athletes, parent_links, team_members, event_attendance, monthly_fees, notifications'
    if legacy:
        locks += ', athlete_fee_settings, fee_courses, fee_deadlines, media_consents'
    locks = ', '.join('public.' + t for t in locks.split(', '))
    return f"""begin;
set local search_path=public,pg_catalog;
set local lock_timeout='2s';
set local statement_timeout='30s';
lock table {locks} in share row exclusive mode;
do $pre$
begin
 if current_user <> 'postgres' or current_setting('server_version_num')::int / 10000 <> 17 or
    ({CATALOG}) is distinct from '{pin}'
 then raise exception 'Unreviewed {target} catalog or already installed'; end if;
end $pre$;
"""


def render(target, commit=False):
    legacy = target == 'legacy'
    parts = [start(target, PINS[target])]
    if legacy:
        parts.append(fragment('legacy_fee_read_guard'))
    parts += [fragment('current_parent_read_guard'), (S/'common.sql').read_text()]
    if legacy:
        media = fragment('legacy_media_role_guard')
        # Preserve the #115 exact original-body check. Only edit the replacement.
        old, new = media.split('end $guard$;')
        marker = '    OR NOT EXISTS ('
        if new.count(marker) != 2:
            raise ValueError('Unexpected consent guard')
        new = new.replace(marker, """    OR NOT EXISTS (
      SELECT FROM public.athletes x WHERE x.team_id=p_team_id AND x.id=p_athlete_id
      AND x.status IN ('active','paused') FOR SHARE
    )
""" + marker, 1)
        parts += [old + 'end $guard$;' + new, (S/'legacy.sql').read_text()]
    expected = 9 if legacy else 3
    parts.append(f"""do $post$
begin
 if (select count(*) from pg_catalog.pg_policies where schemaname='public'
   and policyname in ('v1_live_child','v1_attendance_write','v1_current_parent_read_guard',
       'v1_fee_read_guard','v1_notice_fee_read','v1_consent_read')
   and permissive='RESTRICTIVE' and roles='{{authenticated}}') <> {expected}
 or exists (select from pg_proc where pronamespace='sakura_link_v1'::regnamespace
    and (not prosecdef or has_function_privilege('anon',oid,'execute')
         or not has_function_privilege('authenticated',oid,'execute')))
 then raise exception 'Incomplete access guard'; end if;
end $post$;
""")
    parts.append(CATALOG+';')
    parts.append('commit;' if commit else 'rollback;')
    return '\n'.join(parts)


def restore(target, after, commit=False):
    """Only on a quarantined target, using the recorded successful deployment hash."""
    if not re.fullmatch('[0-9a-f]{64}', after) or after in PINS.values():
        raise ValueError('Expected a distinct recorded post-application fingerprint')
    parts = [start(target, after)]
    if target == 'legacy':
        for table in ('monthly_fees','fee_courses','fee_deadlines','athlete_fee_settings'):
            parts.append(f'drop policy v1_fee_read_guard on public.{table};')
        parts.extend(['drop policy v1_notice_fee_read on public.notifications;',
                      'drop policy v1_consent_read on public.media_consents;',
                      fragment('legacy_media_role_guard').split('$before$')[1]+';',
                      (S/'legacy_chat_before.txt').read_text()+';'])
    parts.extend(['drop policy v1_current_parent_read_guard on public.parent_links;',
                  'drop policy v1_live_child on public.parent_links;',
                  'drop policy v1_attendance_write on public.event_attendance;',
                  'drop function sakura_link_v1.lock_attendance(uuid,uuid);',
                  'drop function sakura_link_v1.linked(uuid,uuid);',
                  'drop schema sakura_link_v1 restrict;',
                  fragment('current_parent_read_guard').split('$before$')[1]+';',
                  f"""do $restore$
begin
 if ({CATALOG}) is distinct from '{PINS[target]}' then
   raise exception 'Restored catalog differs from baseline';
 end if;
end $restore$;""",
                  'commit;' if commit else 'rollback;'])
    return '\n'.join(parts)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', choices=PINS)
    cli.add_argument('--emit-commit', action='store_true', help='Render COMMIT instead of rehearsal ROLLBACK')
    cli.add_argument('--restore-from', metavar='RECORDED_POST_HASH')
    opts = cli.parse_args()
    if opts.restore_from is not None:
        print(restore(opts.target, opts.restore_from, opts.emit_commit))
    else:
        print(render(opts.target, opts.emit_commit))
