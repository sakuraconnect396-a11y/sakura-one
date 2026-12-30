"""Synthetic deliveries on a restored cluster. No external push provider or device."""
from pathlib import Path
import os,json,subprocess,tempfile,socket
from uuid import uuid4


def prepare(db):
    if socket.if_nameindex()!=[(1,'lo')] or not db.info.host.startswith('/tmp/so315-'):
        raise RuntimeError('Isolated PG17 fixture required')
    db.execute(Path('drafts/chat_push_devices_v1.sql').read_text())
    db.execute("update private.chat_push_config_v1 set enabled=true,vapid_public_key=repeat('A',87)")
    db.execute("update public.teams set direct_chat_enabled=true where id='81000000-0000-4000-8000-000000000402'")

def verify(db,call,team,users):
    def device(n,action='enable'):
        endpoint=f'https://web.push.apple.com/fictional-device-{n}'
        args=dict(action=action,p_endpoint=endpoint)
        if action=='enable':
            args.update(p_p256dh='B'*87,p_auth='C'*22,p_vapid='A'*87)
        result=call(n,'rpc/chat_push_device_v1',args)
        assert result['enabled']==(action=='enable')
        return endpoint
    def queue():
        return db.execute('select ticket_id from claim_chat_push_v1(10)').fetchall()
    def authorize(ticket):
        return db.execute('select authorize_chat_push_v1(%s)',(ticket,)).fetchone()[0]
    def reply():
        msg=str(uuid4())
        body=dict(p_team=team,p_to='81000000-0000-4000-8000-000000004000',p_id=msg,p_body='架空の返信')
        for _ in range(2):
            assert call(1201,'rpc/reply_chat_dispatch_v1',body) is True
        assert db.execute('select user_id::text from private.chat_dispatch_recipients_v1 where message_id=%s',(msg,)).fetchall()==[(users[101]['id'],)]
        return msg
    coach=device(101)
    for n in (102,1101,1201,1202):
        device(n)
    assert not queue()
    reply()
    [(ticket,)]=queue()
    assert not queue()
    with db.transaction(force_rollback=True):
        device_id=db.execute('select device_id from private.chat_push_tickets_v1 where id=%s',(ticket,)).fetchone()[0]
        db.execute('update private.chat_push_devices_v1 set enabled=false where id=%s',(device_id,))
        assert authorize(ticket) is None
    with db.transaction(force_rollback=True):
        db.execute("update private.chat_dispatch_recipients_v1 set read_at=now() where message_id=(select message_id from private.chat_push_tickets_v1 where id=%s)",(ticket,))
        assert authorize(ticket) is None
    with db.transaction(force_rollback=True):
        db.execute("update auth.sessions set not_after=now() where id=%s",(users[101]['session'],))
        assert authorize(ticket) is None
    assert authorize(ticket)['endpoint']==coach
    assert authorize(ticket) is None
    print('PASS parent reply -> coach only, no stale, duplicate, disabled, expired or read delivery',flush=True)
    payload=subprocess.check_output(['node','--input-type=module','-e',"import {CHAT_PUSH_NOTICE} from './drafts/chat-web-push-worker-v1.mjs';console.log(JSON.stringify(CHAT_PUSH_NOTICE))"])
    assert json.loads(payload)=={'kind':'sakura-chat-new'}
    with tempfile.TemporaryDirectory() as home:
        subprocess.run([os.environ['PUSH_PY'],Path(__file__).with_name('external_push_client_315.py')],input=payload,env=dict(os.environ,HOME=home),check=True)
    assert db.execute('select finish_chat_push_v1(%s,true,false)',(ticket,)).fetchone()[0]
    device(101,'disable')
    reply()
    assert not queue()
    print('PASS OFF and no other household receives a notification',flush=True)
