-- Only for the disposable catalog recovery rehearsal. No persisted messages.
begin;
update public.teams set direct_chat_enabled=true where id='00000000-0000-0000-0000-000000000001';
create function pg_temp.scoped_inbox() returns setof uuid language sql as $$
 select id from public.list_chat_dispatch_v1('00000000-0000-0000-0000-000000000001')
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if public.send_chat_dispatch_v1('00000000-0000-0000-0000-000000000001',
  '89000000-0000-0000-0000-000000000001','broadcast',null,'架空の一斉連絡',
  public.preview_chat_dispatch_v1('00000000-0000-0000-0000-000000000001','broadcast',null)->>'stamp') is distinct from true
 then raise exception 'Recovered coach dispatch did not save'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if not exists(select from pg_temp.scoped_inbox() as id where id='89000000-0000-0000-0000-000000000001')
 or public.reply_chat_dispatch_v1('00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000002',
  '89000000-0000-0000-0000-000000000001','架空の個別返信') is distinct from true
 then raise exception 'Recovered private reply unavailable'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ begin
 if exists(select from pg_temp.scoped_inbox() as id where id='89000000-0000-0000-0000-000000000002')
 then raise exception 'Private reply was visible to another recipient'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if not exists(select from pg_temp.scoped_inbox() as id where id='89000000-0000-0000-0000-000000000002')
 then raise exception 'Coach could not see the recovered private reply'; end if;
end $$;
do $$ begin
 if public.send_chat_dispatch_v1('00000000-0000-0000-0000-000000000001',
  '89000000-0000-0000-0000-000000000003','athlete_all',null,'架空の選手グループ',
  public.preview_chat_dispatch_v1('00000000-0000-0000-0000-000000000001','athlete_all',null)->>'stamp',true) is distinct from true
 then raise exception 'Recovered discussion unavailable'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ begin
 if public.reply_chat_group_v1('00000000-0000-0000-0000-000000000001',
  '89000000-0000-0000-0000-000000000003','89000000-0000-0000-0000-000000000004','架空の返信',
  public.preview_chat_group_v1('00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000003')->>'stamp') is distinct from true
 then raise exception 'Recovered group reply unavailable'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select from pg_temp.scoped_inbox() as id where id in ('89000000-0000-0000-0000-000000000003','89000000-0000-0000-0000-000000000004'))
 then raise exception 'Athlete group visible to guardian'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if public.withdraw_chat_group_reply_v1('00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000004') is distinct from true
 then raise exception 'Recovered group moderation unavailable'; end if;
end $$;
rollback;
