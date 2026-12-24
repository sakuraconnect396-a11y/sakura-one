-- Existing send-time recipient snapshots are the only source of unread state.
-- No push, no message body/name copied to notifications, no changes to legacy notices.
begin;
alter table private.chat_dispatch_recipients_v1 add column read_at timestamptz;
create index chat_dispatch_v1_unread_actor on private.chat_dispatch_recipients_v1(user_id,message_id) where read_at is null;
-- Match list_chat_dispatch_v1's recipient branch exactly, additionally excluding
-- the sender and withdrawn messages. The caller is always auth.uid().
create function private.chat_visible_incoming_v1(p_team uuid,p_ids uuid[] default null)
returns table(message_id uuid,read_at timestamptz)
language sql stable security invoker set search_path='' as $$
 select r.message_id,r.read_at
 from private.chat_dispatch_recipients_v1 r
 join private.chat_dispatch_v1 d on d.id=r.message_id
 left join private.chat_dispatch_v1 thread on thread.id=d.reply_to and thread.team_id=d.team_id
 cross join lateral (select private.team_message_role_052(d.team_id,auth.uid()) kind) a
 where r.user_id=auth.uid() and a.kind is not null and r.role=a.kind
  and d.author_id<>auth.uid() and d.withdrawn_at is null
  and (p_team is null or d.team_id=p_team)
  and (p_ids is null or d.id=any(p_ids))
  and ((d.scope<>'group_reply' and a.kind=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,auth.uid()))
   or (d.scope='group_reply' and thread.discussion and
      ((a.kind='coach' and thread.author_id=auth.uid())
       or (a.kind in ('athlete','parent') and a.kind=private.chat_dispatch_target_v1(thread.team_id,thread.scope,thread.subject,auth.uid())))))
$$;
revoke all on function private.chat_visible_incoming_v1(uuid,uuid[]) from public,anon,authenticated;

create function public.get_chat_unread_total_v1()
returns integer language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null then raise exception 'Membership required' using errcode='42501';end if;
 return (select count(*)::integer from (select 1 from private.chat_visible_incoming_v1(null,null) where read_at is null limit 1000) s);
end $$;
create function public.get_chat_unread_v1(p_team uuid,p_ids uuid[] default '{}'::uuid[])
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or private.team_message_role_052(p_team,auth.uid()) is null then raise exception 'Membership required' using errcode='42501';end if;
 if p_ids is null or cardinality(p_ids)>30 or array_position(p_ids,null) is not null or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid message IDs' using errcode='22023';end if;
 return jsonb_build_object('count',(select count(*) from (select 1 from private.chat_visible_incoming_v1(p_team,null) where read_at is null limit 1000) s),
  'unread_ids',(select coalesce(jsonb_agg(message_id order by message_id),'[]'::jsonb) from private.chat_visible_incoming_v1(p_team,p_ids) where read_at is null),
  'visible_ids',(select coalesce(jsonb_agg(message_id order by message_id),'[]'::jsonb) from private.chat_visible_incoming_v1(p_team,p_ids)));
end $$;
create function public.mark_chat_read_v1(p_team uuid,p_ids uuid[])
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); permitted boolean;
begin
 if actor is null or private.team_message_role_052(p_team,actor) is null then raise exception 'Membership required' using errcode='42501';end if;
 if p_ids is null or cardinality(p_ids) not between 1 and 30 or array_position(p_ids,null) is not null or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid message IDs' using errcode='22023';end if;
 -- Never mark an unseen or unauthorized ID, and never partially acknowledge
 -- a stale batch. Already-read IDs are idempotent and retain their timestamp.
 with eligible as materialized(select v.message_id from private.chat_visible_incoming_v1(p_team,p_ids) v),
 changed as (update private.chat_dispatch_recipients_v1 r set read_at=clock_timestamp()
 where r.user_id=actor and r.read_at is null and r.message_id in (select message_id from eligible)
 and (select count(*) from eligible)=cardinality(p_ids) returning r.message_id)
 select (select count(*) from eligible)=cardinality(p_ids) into permitted;
 return permitted;
end $$;
revoke all on function public.get_chat_unread_total_v1(),public.get_chat_unread_v1(uuid,uuid[]),public.mark_chat_read_v1(uuid,uuid[]) from public,anon,authenticated;
grant execute on function public.get_chat_unread_total_v1(),public.get_chat_unread_v1(uuid,uuid[]),public.mark_chat_read_v1(uuid,uuid[]) to authenticated;
commit;
