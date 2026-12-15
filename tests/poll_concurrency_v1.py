"""Revoke access while a poll, chat or note write is blocked in a disposable cluster."""
import psycopg
from fee_concurrency_v1 import ROOT, check, isolated_cluster, wait_for_lock
from makeup_concurrency_v1 import begin, team


def rehearse(directory):
    def connect():
        return psycopg.connect(host=directory, port=5432, user='postgres', dbname='postgres',
                               autocommit=True, options='-c statement_timeout=10000')

    with connect() as first, connect() as second:
        first.execute((ROOT / 'tests/makeup_fixture.sql').read_text())
        first.execute('create table public.teams(id uuid primary key)')
        first.execute('insert into public.teams values (%s)', (team,))
        seed = (ROOT / 'tests/makeup_checks.sql').read_text().split('set role authenticated;', 1)[0]
        first.execute(seed.removeprefix('\\set ON_ERROR_STOP on'))
        first.execute((ROOT / 'drafts/team_polls_052.sql').read_text())
        create = """select public.team_poll_create_052(%s,'Fixture',array['A','B'],false,now()+interval '1 day')"""
        begin(first, 1)
        poll = first.execute(create, (team,)).fetchone()[0]
        first.execute('commit')

        def deny(user, change, sql, params):
            first.execute('begin')
            first.execute(change)
            begin(second, user)
            try:
                with check.assertRaises(psycopg.errors.InsufficientPrivilege):
                    wait_for_lock(first, second, False, lambda: second.execute(sql, params))
            finally:
                second.execute('rollback')

        lock = 'select * from private.team_polls_052 for update; '
        vote = 'select public.team_poll_vote_052(%s,%s,%s::integer[])'
        for choices in ([1], []):
            if not choices:
                begin(first, 3)
                first.execute(vote, (team, poll, [2]))
                first.execute('commit')
            deny(3, lock+'delete from public.parent_links', vote, (team, poll, choices))
            check.assertEqual(first.execute('select choices from private.team_ballots_052').fetchall(),
                              [] if choices else [([2],)])
            first.execute("insert into public.parent_links select team_id,id,'00000000-0000-0000-0000-000000000003' from public.athletes")
        print('PASS unlinked parent cannot vote or withdraw after waiting')
        revoke = "delete from public.team_members where role='coach'"
        first.execute((ROOT / 'drafts/team_messages_052.sql').read_text())
        for role in ('anon', 'authenticated'):
            check.assertFalse(first.execute(
                "select has_function_privilege(%s, 'private.team_message_role_052(uuid,uuid)', 'execute')",
                (role,)).fetchone()[0])
        write = 'select public.team_messages_write_052(%s,%s,%s,%s,%s,%s)'
        mid = '40000000-0000-0000-0000-000000000001'
        post = (team, mid, 'send', 'Fixture', '', None)
        gate = 'lock table private.team_messages_052 in share mode; '
        unlink = 'delete from public.parent_links'
        relink = """insert into public.parent_links select team_id,id,
                    '00000000-0000-0000-0000-000000000003' from public.athletes"""
        deny(3, gate+unlink, write, post)
        check.assertEqual(first.execute('select count(*) from private.team_messages_052').fetchone(), (0,))
        first.execute(relink)
        begin(first, 3)
        check.assertTrue(first.execute(write, post).fetchone()[0])
        first.execute('commit')
        print('PASS unlinked parent cannot publish a delayed chat message')

        row_lock = 'select * from private.team_messages_052 for update; '
        deny(3, row_lock+unlink, write, (team, mid, 'edit', 'Changed', None, 1))
        first.execute(relink)
        # Keeping parent access must not preserve the power to moderate other authors.
        first.execute("insert into public.team_members values(%s,'00000000-0000-0000-0000-000000000001','parent')", (team,))
        first.execute("""insert into public.parent_links select team_id,id,
                         '00000000-0000-0000-0000-000000000001' from public.athletes""")
        deny(1, gate+revoke, write, (team, '40000000-0000-0000-0000-000000000002', 'send', 'Coach', '', None))
        restore_coach = "insert into public.team_members values(%s,'00000000-0000-0000-0000-000000000001','coach')"
        first.execute(restore_coach, (team,))
        deny(1, row_lock+revoke, write, (team, mid, 'archive', None, None, 1))
        begin(first, 1)
        visible = first.execute('select public.team_messages_list_052(%s)', (team,)).fetchone()[0]
        check.assertEqual([message['body'] for message in visible], ['Fixture'])
        first.execute('commit')
        first.execute(restore_coach, (team,))
        check.assertEqual(first.execute('select body,revision,archived from private.team_messages_052').fetchall(),
                          [('Fixture', 1, False)])
        print('PASS delayed edit, coach attribution and moderation require current access')

        # Match the stable access predicate used by the deployed-style RLS fixture.
        first.execute('alter function public.is_team_coach(uuid) stable')
        first.execute('grant select on public.team_members, public.athletes, public.parent_links to authenticated')
        first.execute((ROOT / 'drafts/team_notes_052.sql').read_text())
        publish = """insert into public.team_notes_052(team_id,title,body)
                     values(%s,'Fixture','Original') returning id"""
        note_lock = 'select * from public.team_notes_052 for update; '
        begin(first, 1)
        note = first.execute(publish, (team,)).fetchone()[0]
        first.execute('commit')
        for change in ("body='Changed'", 'archived=true'):
            deny(1, note_lock+revoke,
                 f'update public.team_notes_052 set {change} where id=%s and revision=1 returning revision',
                 (note,))
            first.execute(restore_coach, (team,))
        # A reference check can wait after the insert policy already passed.
        deny(1, 'select * from public.teams for update; '+revoke, publish, (team,))
        first.execute(restore_coach, (team,))
        check.assertEqual(first.execute('select body,revision,archived from public.team_notes_052').fetchall(),
                          [('Original', 1, False)])
        print('PASS delayed note edits, withdrawals and publication reject revoked coach access')

        deny(1, lock+revoke, 'select public.team_poll_close_052(%s,%s)', (team, poll))
        check.assertEqual(first.execute('select closed from private.team_polls_052').fetchall(), [(False,)])
        print('PASS removed coach cannot close after waiting')
        first.execute("insert into public.team_members values(%s,'00000000-0000-0000-0000-000000000001','coach')", (team,))
        deny(1, 'lock table private.team_polls_052 in share mode; '+revoke, create, (team,))
        check.assertEqual(first.execute('select count(*) from private.team_polls_052').fetchone(), (1,))
        print('PASS removed coach cannot publish after waiting')


if __name__ == '__main__':
    isolated_cluster(rehearse)
