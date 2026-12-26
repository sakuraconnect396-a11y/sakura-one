"""One synthetic roster across the guarded beta replay. No external API calls."""
from uuid import UUID
from unittest import TestCase

import psycopg

check = TestCase()

def journey(db, batch=1, keep_family=False):
    def uid(n):
        return UUID(f'78000000-0000-4000-8000-{batch*1000+n:012}')


    team, event, coach, parent, other = map(uid, (101,102,1,2,3))
    players = [uid(n) for n in (11,12,13)]
    children = [uid(n) for n in (21,22,23)]
    first, sibling, unrelated = children
    def admin(sql, args=()):
        db.execute('reset role')
        db.execute("select set_config('request.jwt.claim.sub','',true)")
        db.execute(sql,args)
    def as_user(user, sql, args=()):
        db.execute('set local role authenticated')
        db.execute("select set_config('request.jwt.claim.sub',%s,true)",(str(user),))
        cur=db.execute(sql,args)
        return cur.fetchall() if cur.description else []
    def one(user,sql,args=()):
        rows = as_user(user,sql,args)
        check.assertEqual(len(rows),1)
        return rows[0][0]
    def ids(user,table):
        field='id' if table=='athletes' else 'athlete_id'
        return [r[0] for r in as_user(user,f'select {field} from {table} where team_id=%s order by 1',(team,))]
    def accept(user,child,role):
        code=one(coach,'select create_invite(%s,%s,%s)',(team,child,role))
        check.assertEqual(one(user,'select accept_invite(%s)',(code,)),team)

    admin('insert into auth.users(id) select unnest(%s::uuid[])',([coach,parent,other,*players],))
    admin("insert into teams(id,name) values (%s,'架空桜'),(%s,'架空別チーム')",(team,uid(103)))
    admin("insert into team_members(team_id,user_id,role) values (%s,%s,'coach'),(%s,%s,'coach')",
          (team,coach,uid(103),other))
    for i,(child,user) in enumerate(zip(children,players)):
        as_user(coach,"""insert into athletes(team_id,id,name,grade,event,status,competition_category)
                values (%s,%s,%s,'中1','100m','active','male')""",(team,child,f'架空選手{i}'))
        accept(user,child,'athlete')
        if child!=unrelated:
            accept(parent,child,'parent')
        check.assertEqual(ids(user,'athletes'),[child])
    check.assertEqual(ids(parent,'athletes'),[first,sibling])
    check.assertEqual(ids(other,'athletes'),[])
    print('PASS invite to three players and one sibling family',flush=True)
    as_user(coach,"""insert into team_events(team_id,id,event_type,event_date,title,attendance_required)
            values (%s,%s,'competition','2026-12-12','架空大会',true)""",(team,event))
    for child in children:
        as_user(coach,'insert into event_attendance(team_id,event_id,athlete_id) values (%s,%s,%s)',(team,event,child))
    def answer():
        return as_user(parent,"""update event_attendance set status='absent',reason='架空都合'
            where team_id=%s and event_id=%s and athlete_id=%s returning athlete_id""",(team,event,first))
    check.assertEqual(answer(),[(first,)])
    for user in (coach,players[0]):
        check.assertEqual(one(user,'select status from event_attendance where event_id=%s and athlete_id=%s',(event,first)),'absent')
    check.assertEqual(ids(parent,'event_attendance'),[first,sibling])
    print('PASS parent attendance visible to coach and child',flush=True)

    create_log="select create_training_diary_once(%s,%s,%s,'2026-12-11','架空練習','{}')"
    args=(uid(300),team,first)
    receipt=one(players[0],create_log,args)
    check.assertEqual(one(players[0],create_log,args),receipt)
    check.assertEqual(ids(coach,'training_logs'),[first])
    check.assertEqual(ids(parent,'training_logs'),[])
    # Seed the consent row: this archived replay lacks the beta settings interface.
    admin('insert into diary_parent_grants(team_id,athlete_id,owner_id) values (%s,%s,%s)',(team,first,players[0]))
    check.assertEqual(ids(parent,'training_logs'),[first])
    print('PASS idempotent diary and explicit sharing',flush=True)

    one(coach,"select ranking_set_visibility_v1(%s,'competition',true)",(team,))
    consent="select ranking_own_consent_v1(%s,%s,'competition',%s)"
    for i,(child,user) in enumerate(zip(children,players)):
        as_user(user,"""insert into competition_records
            (team_id,athlete_id,event,competition_date,competition_name,result_value,result_unit,official,wind)
            values (%s,%s,'100m','2026-12-12','架空大会',%s,'seconds',true,0)""",(team,child,12+i))
        check.assertEqual(one(coach,"update competition_records set approval_status='approved' where athlete_id=%s returning approval_status",(child,)),'approved')
        check.assertTrue(one(user,consent,(team,child,True)))
        if child!=unrelated:
            check.assertTrue(one(parent,consent,(team,child,True)))
    rank="""select result_value from ranking_read_rows_v1(%s,'competition',
               '2026-12-01','2026-12-31','100m','seconds') order by 1"""
    check.assertEqual(ids(parent,'competition_records'),[first,sibling])
    check.assertEqual(as_user(players[0],rank,(team,)),[(12,),(13,),(14,)])
    check.assertFalse(one(parent,consent,(team,first,False)))
    check.assertEqual(as_user(players[0],rank,(team,)),[])
    print('PASS coach approval, family consent, ranking threshold and withdrawal',flush=True)

    # Seed three invoices; receipt changes must use the coach RPC.
    for i,child in enumerate(children):
        admin("""insert into monthly_fees(id,team_id,athlete_id,billing_month,course_name,
              base_amount,discount_amount,payment_method)
              values (%s,%s,%s,'2026-12-01','架空コース',%s,0,'bank')""",
              (uid(400+i),team,child,9000+i*500))
    check.assertEqual(ids(coach,'monthly_fees'),children)
    check.assertEqual(ids(parent,'monthly_fees'),[first,sibling])
    for user in (*players,other):
        check.assertEqual(ids(user,'monthly_fees'),[])
    for user in (players[0],parent,other):
        with check.assertRaises(psycopg.errors.InsufficientPrivilege), db.transaction():
            one(user,"select set_fee_receipt_expected_v1(%s,%s,'{}')",(team,uid(400)))
    check.assertTrue(one(coach,"""select set_fee_receipt_expected_v1(team_id,id,to_jsonb(m))
                         from monthly_fees m where id=%s""",(uid(400),)))
    check.assertEqual(as_user(parent,"select payment_status,amount from monthly_fees where team_id=%s order by athlete_id",
                              (team,)),[('paid',9000),('unpaid',9500)])
    print('PASS separate sibling payments and no monetary rows for players',flush=True)

    preview=one(coach,"select preview_chat_dispatch_v1(%s,'parent_all',null)",(team,))
    check.assertEqual(preview['count'],1)
    message=uid(500)
    send="select send_chat_dispatch_v1(%s,%s,'parent_all',null,'架空の連絡',%s)"
    for _ in range(2):
        check.assertTrue(one(coach,send,(team,message,preview['stamp'])))
    messages="select body from list_chat_dispatch_v1(%s) where id=%s"
    check.assertEqual(as_user(parent,messages,(team,message)),[('架空の連絡',)])
    check.assertEqual(as_user(players[0],messages,(team,message)),[])
    print('PASS parent chat once after repeat, athlete excluded',flush=True)

    notice="""select id from notifications where team_id=%s and reference_id=%s and notification_type='attendance'"""
    received=as_user(coach,notice,(team,event))
    check.assertEqual(len(received),1)
    check.assertEqual(as_user(parent,notice,(team,event)),[])
    check.assertEqual(as_user(other,notice,(team,event)),[])
    print('PASS attendance notice only to intended coach',flush=True)
    if keep_family:
        return
    for child in (first,sibling):
        admin('delete from parent_links where team_id=%s and athlete_id=%s and parent_user_id=%s',
              (team,child,parent))
        expected=[sibling] if child==first else []
        for table in ('athletes','monthly_fees','event_attendance','competition_records'):
            check.assertEqual(ids(parent,table),expected)
        check.assertEqual(ids(parent,'training_logs'),[])
        check.assertEqual(answer(),[])
        if expected:
            check.assertEqual(as_user(parent,messages,(team,message)),[('架空の連絡',)])
    check.assertEqual(as_user(parent,messages,(team,message)),[])
    check.assertEqual(ids(coach,'monthly_fees'),children)
    check.assertEqual(ids(players[0],'training_logs'),[first])
    print('PASS sequential unlink preserves sibling and staff, last link revokes family chat',flush=True)

    # A new invitation grants only the selected sibling, never both former links.
    accept(parent,sibling,'parent')
    for table in ('athletes','monthly_fees','event_attendance','competition_records'):
        check.assertEqual(ids(parent,table),[sibling])
    check.assertEqual(ids(parent,'training_logs'),[])
    check.assertEqual(answer(),[])
    print('PASS re-invite to B does not reopen A',flush=True)
