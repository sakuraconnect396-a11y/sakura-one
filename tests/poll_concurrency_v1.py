"""Revoke access while a poll write is blocked in a disposable cluster."""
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
        deny(1, lock+revoke, 'select public.team_poll_close_052(%s,%s)', (team, poll))
        check.assertEqual(first.execute('select closed from private.team_polls_052').fetchall(), [(False,)])
        print('PASS removed coach cannot close after waiting')
        first.execute("insert into public.team_members values(%s,'00000000-0000-0000-0000-000000000001','coach')", (team,))
        deny(1, 'lock table private.team_polls_052 in share mode; '+revoke, create, (team,))
        check.assertEqual(first.execute('select count(*) from private.team_polls_052').fetchone(), (1,))
        print('PASS removed coach cannot publish after waiting')


if __name__ == '__main__':
    isolated_cluster(rehearse)
