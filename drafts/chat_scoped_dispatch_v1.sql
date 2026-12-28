-- Candidate after team_messages_052 and team_locations. No legacy writes or permissions changed.
begin;
create table private.chat_dispatch_v1(
 id uuid primary key,
 team_id uuid not null references public.teams(id),
 author_id uuid not null references auth.users(id),
 author_role text not null check(author_role in ('coach','athlete','parent')),
 author_label text,
 target_label text,
 scope text not null check(scope in ('broadcast','athlete_direct','athlete_campus','athlete_all','parent_direct','parent_campus','parent_all','coach_reply','group_reply')),
 subject uuid,
 audience_stamp text,
 discussion boolean not null default false,
 withdrawn_at timestamptz,
 withdrawn_by uuid references auth.users(id),
 reply_to uuid references private.chat_dispatch_v1(id),
 body text not null check(char_length(body)<=2000 and body ~ '[^[:space:]　]'),
 created_at timestamptz not null default clock_timestamp(),
 check((scope in ('coach_reply','group_reply'))=(reply_to is not null)),
 check(not discussion or scope in ('athlete_campus','athlete_all','parent_campus','parent_all')),
 check((withdrawn_at is null)=(withdrawn_by is null)),
 check((scope='coach_reply')=(audience_stamp is null))
);
create index chat_dispatch_v1_team_order on private.chat_dispatch_v1(team_id,created_at desc,id desc);
create table private.chat_dispatch_recipients_v1(
 message_id uuid not null references private.chat_dispatch_v1(id),
 user_id uuid not null references auth.users(id),
 role text not null check(role in ('coach','athlete','parent')),
 primary key(message_id,user_id)
);
create index chat_dispatch_v1_inbox on private.chat_dispatch_recipients_v1(user_id,message_id);
alter table private.chat_dispatch_v1 enable row level security;
alter table private.chat_dispatch_recipients_v1 enable row level security;
revoke all on private.chat_dispatch_v1,private.chat_dispatch_recipients_v1 from public,anon,authenticated;

-- A user has one effective role. Membership/revocations match legacy chat's rules.
-- Campus matches only a currently active affiliation of the student or linked child.
create function private.chat_dispatch_target_v1(t uuid,k text,s uuid,u uuid) returns text
language sql stable security invoker set search_path='' as $$
 with actor as (select private.team_message_role_052(t,u) as role)
 select actor.role from actor where case k
  when 'broadcast' then s is null
  when 'athlete_all' then s is null and role='athlete'
  when 'parent_all' then s is null and role='parent'
  when 'athlete_direct' then s=u and role='athlete'
  when 'parent_direct' then s=u and role='parent'
  when 'coach_reply' then s=u and role='coach'
  when 'athlete_campus' then role='athlete' and exists(
   select 1 from public.athletes a
   join public.athlete_locations l on (l.team_id,l.athlete_id)=(a.team_id,a.id)
   join public.team_locations v on (v.team_id,v.id)=(l.team_id,l.location_id) and v.is_active
   where a.team_id=t and a.user_id=u and a.status='active' and v.id=s)
  when 'parent_campus' then role='parent' and exists(
   select 1 from public.parent_links p
   join public.athletes a on (a.team_id,a.id)=(p.team_id,p.athlete_id)
   join public.athlete_locations l on (l.team_id,l.athlete_id)=(a.team_id,a.id)
   join public.team_locations v on (v.team_id,v.id)=(l.team_id,l.location_id) and v.is_active
   where p.team_id=t and p.parent_user_id=u and a.status='active' and v.id=s)
  else false end
$$;

create function private.chat_dispatch_recipients_v1(t uuid,k text,s uuid,author uuid)
returns table(user_id uuid,role text) language sql stable security invoker set search_path='' as $$
 select m.user_id,v.role
 from (select distinct tm.user_id from public.team_members tm where tm.team_id=t and tm.user_id<>author
  and (k not in ('athlete_direct','parent_direct','coach_reply') or tm.user_id=s)) m
 cross join lateral (select private.chat_dispatch_target_v1(t,k,s,m.user_id) role) v
 where v.role is not null
$$;

-- Used before showing a recipient count and again at send time. A preview never grants access.
create function private.check_chat_dispatch_scope_v1(t uuid,k text,s uuid) returns void
language plpgsql stable security invoker set search_path='' as $$
begin
 if auth.uid() is null or private.team_message_role_052(t,auth.uid()) is distinct from 'coach'
 then raise exception 'Coach access required' using errcode='42501'; end if;
 if k is null or k not in ('broadcast','athlete_all','parent_all','athlete_campus','parent_campus','athlete_direct','parent_direct')
   or ((k in ('broadcast','athlete_all','parent_all'))<>(s is null))
 then raise exception 'Invalid audience' using errcode='22023'; end if;
 if k in ('athlete_campus','parent_campus') and not exists(
  select 1 from public.team_locations v where v.team_id=t and v.id=s and v.is_active)
 then raise exception 'Unavailable venue' using errcode='22023'; end if;
 if k in ('athlete_direct','parent_direct') and not exists(
  select 1 from public.teams v where v.id=t and v.direct_chat_enabled)
 then raise exception 'Direct messaging is disabled' using errcode='42501'; end if;
end $$;

create function public.preview_chat_dispatch_v1(p_team uuid,p_scope text,p_subject uuid default null)
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 perform private.check_chat_dispatch_scope_v1(p_team,p_scope,p_subject);
 return (select jsonb_build_object('count',count(*),'stamp',
   encode(sha256(convert_to(coalesce(string_agg(r.user_id::text||':'||r.role,',' order by r.user_id),''),'UTF8')),'hex'))
  from private.chat_dispatch_recipients_v1(p_team,p_scope,p_subject,auth.uid()) r);
end $$;

-- Approved labels are snapshotted for the coach's history. Never read auth profile data.
create function private.chat_dispatch_contact_label_v1(t uuid,u uuid,k text) returns text
language sql stable security invoker set search_path='' as $$
 with names as (
  select a.name from public.athletes a where k='athlete' and a.team_id=t and a.user_id=u and a.status='active'
  union all
  select a.name from public.parent_links p
   join public.athletes a on (p.team_id,p.athlete_id)=(a.team_id,a.id)
   where k='parent' and p.team_id=t and p.parent_user_id=u and a.status='active'
 ), combined as (select left(string_agg(distinct name,'・' order by name),120) names from names)
 select case k when 'athlete' then coalesce(names,'選手') when 'parent' then
  coalesce(names||' の','')||'保護者（ID '||
  upper(left(encode(sha256(convert_to(t::text||':'||u::text,'UTF8')),'hex'),10))||'）' else null end
 from combined
$$;

-- The selector never loads email addresses or another team's users.
-- For a guardian use linked athlete names and a stable team-local identifier.
create function public.list_chat_targets_v1(p_team uuid,p_scope text,p_after uuid default null)
returns table(id uuid,label text) language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or private.team_message_role_052(p_team,auth.uid()) is distinct from 'coach'
 then raise exception 'Coach access required' using errcode='42501'; end if;
 if p_scope in ('athlete_campus','parent_campus') then
  return query select l.id,l.name from public.team_locations l
   where l.team_id=p_team and l.is_active and (p_after is null or l.id>p_after)
   order by l.id limit 31;
 elsif p_scope in ('athlete_direct','parent_direct') then
  if not exists(select 1 from public.teams t where t.id=p_team and t.direct_chat_enabled)
  then raise exception 'Direct messaging is disabled' using errcode='42501'; end if;
  return query
   select m.user_id,private.chat_dispatch_contact_label_v1(p_team,m.user_id,split_part(p_scope,'_',1))
   from (select distinct tm.user_id from public.team_members tm where tm.team_id=p_team
      and tm.user_id<>auth.uid() and (p_after is null or tm.user_id>p_after)) m
   where private.chat_dispatch_target_v1(p_team,p_scope,m.user_id,m.user_id) is not null
   order by m.user_id limit 31;
 else raise exception 'Invalid audience' using errcode='22023';
 end if;
end $$;

create function public.send_chat_dispatch_v1(p_team uuid,p_id uuid,p_scope text,p_subject uuid,p_body text,p_stamp text,p_discussion boolean default false)
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); old private.chat_dispatch_v1%rowtype; actual_stamp text; recipient_count bigint; label text;
begin
 if p_discussion is null or (p_discussion and p_scope not in ('athlete_campus','athlete_all','parent_campus','parent_all'))
  or p_id is null or p_stamp is null or p_stamp !~ '^[0-9a-f]{64}$' or p_body is null or char_length(btrim(p_body))>2000 or p_body !~ '[^[:space:]　]'
 then raise exception 'Invalid message' using errcode='22023'; end if;
 perform private.check_chat_dispatch_scope_v1(p_team,p_scope,p_subject);
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('chat_dispatch_v1:'||p_id::text,0));
 perform private.check_chat_dispatch_scope_v1(p_team,p_scope,p_subject);
 select * into old from private.chat_dispatch_v1 d where d.id=p_id;
 if found then
  return (old.team_id,old.author_id,old.scope,old.subject,old.body,old.audience_stamp,old.discussion)
    is not distinct from (p_team,actor,p_scope,p_subject,btrim(p_body),p_stamp,p_discussion);
 end if;
 label:=case when p_scope in ('athlete_direct','parent_direct')
  then private.chat_dispatch_contact_label_v1(p_team,p_subject,split_part(p_scope,'_',1))
  when p_scope in ('athlete_campus','parent_campus')
  then (select l.name from public.team_locations l where l.team_id=p_team and l.id=p_subject)
  else null end;
 insert into private.chat_dispatch_v1(id,team_id,author_id,author_role,scope,subject,body,audience_stamp,target_label,discussion)
 values(p_id,p_team,actor,'coach',p_scope,p_subject,btrim(p_body),p_stamp,label,p_discussion);
 insert into private.chat_dispatch_recipients_v1(message_id,user_id,role)
 select p_id,r.user_id,r.role from private.chat_dispatch_recipients_v1(p_team,p_scope,p_subject,actor) r;
 select count(*),encode(sha256(convert_to(coalesce(string_agg(r.user_id::text||':'||r.role,',' order by r.user_id),''),'UTF8')),'hex')
 into recipient_count,actual_stamp from private.chat_dispatch_recipients_v1 r where r.message_id=p_id;
 if actual_stamp is distinct from p_stamp then
  raise exception 'Audience changed; confirm again' using errcode='40001';
 end if;
 if recipient_count=0 then raise exception 'No eligible recipients' using errcode='22023'; end if;
 perform private.check_chat_dispatch_scope_v1(p_team,p_scope,p_subject);
 return true;
end $$;

-- Replying to a received message addresses the sending coach only, not that audience.
create function public.reply_chat_dispatch_v1(p_team uuid,p_id uuid,p_to uuid,p_body text)
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); kind text; coach uuid; old private.chat_dispatch_v1%rowtype;
begin
 if p_id is null or p_to is null or p_body is null or char_length(btrim(p_body))>2000 or p_body !~ '[^[:space:]　]'
 then raise exception 'Invalid message' using errcode='22023'; end if;
 if actor is null then raise exception 'Membership required' using errcode='42501'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('chat_dispatch_v1:'||p_id::text,0));
 select d.author_id,r.role into coach,kind
 from private.chat_dispatch_v1 d
 join private.chat_dispatch_recipients_v1 r on r.message_id=d.id and r.user_id=actor
 join public.teams t on t.id=d.team_id and t.direct_chat_enabled
 where d.team_id=p_team and d.id=p_to and d.author_role='coach' and d.reply_to is null
   and r.role in ('athlete','parent') and r.role=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,actor)
   and private.team_message_role_052(d.team_id,d.author_id)='coach';
 if not found then raise exception 'Private reply unavailable' using errcode='42501'; end if;
 select * into old from private.chat_dispatch_v1 d where d.id=p_id;
 if found then
  return (old.team_id,old.author_id,old.scope,old.reply_to,old.body)
    is not distinct from (p_team,actor,'coach_reply'::text,p_to,btrim(p_body));
 end if;
 insert into private.chat_dispatch_v1(id,team_id,author_id,author_role,scope,subject,reply_to,body,author_label)
 values(p_id,p_team,actor,kind,'coach_reply',coach,p_to,btrim(p_body),
  private.chat_dispatch_contact_label_v1(p_team,actor,kind));
 insert into private.chat_dispatch_recipients_v1(message_id,user_id,role) values(p_id,coach,'coach');
 if not exists (
  select 1 from private.chat_dispatch_v1 d join public.teams t on t.id=d.team_id and t.direct_chat_enabled
  where d.id=p_to and d.team_id=p_team and kind=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,actor)
   and private.team_message_role_052(d.team_id,d.author_id)='coach')
 then raise exception 'Private reply unavailable' using errcode='42501'; end if;
 return true;
end $$;

-- A coach opens a discussion explicitly on a single-role message. Replies can
-- reach only original recipients who still match that role and campus.
create function private.chat_group_scope_v1(t uuid,p uuid,actor uuid)
returns table(coach uuid,kind text,topic_scope text,topic_subject uuid)
language sql stable security invoker set search_path='' as $$
 select d.author_id,v.kind,d.scope,d.subject
 from private.chat_dispatch_v1 d
 left join private.chat_dispatch_recipients_v1 r on r.message_id=d.id and r.user_id=actor
 cross join lateral (select private.team_message_role_052(t,actor) kind) v
 where d.team_id=t and d.id=p and d.discussion and d.reply_to is null and d.author_role='coach'
  and private.team_message_role_052(t,d.author_id)='coach'
  and ((actor=d.author_id and v.kind='coach') or
    (r.role=v.kind and r.role in ('athlete','parent')
      and r.role=private.chat_dispatch_target_v1(t,d.scope,d.subject,actor)))
$$;

create function private.chat_group_recipients_v1(t uuid,p uuid,actor uuid)
returns table(user_id uuid,role text) language sql stable security invoker set search_path='' as $$
 select r.user_id,r.role
 from private.chat_group_scope_v1(t,p,actor) g
 join private.chat_dispatch_recipients_v1 r on r.message_id=p
 where r.user_id<>actor and r.role in ('athlete','parent')
   and r.role=private.chat_dispatch_target_v1(t,g.topic_scope,g.topic_subject,r.user_id)
 union all
 select g.coach,'coach' from private.chat_group_scope_v1(t,p,actor) g where g.coach<>actor
$$;

create function public.preview_chat_group_v1(p_team uuid,p_to uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if not exists(select 1 from private.chat_group_scope_v1(p_team,p_to,auth.uid()))
 then raise exception 'Group reply unavailable' using errcode='42501'; end if;
 return (select jsonb_build_object('count',count(*),'stamp',
  encode(sha256(convert_to(coalesce(string_agg(r.user_id::text||':'||r.role,',' order by r.user_id),''),'UTF8')),'hex'))
  from private.chat_group_recipients_v1(p_team,p_to,auth.uid()) r);
end $$;

create function public.reply_chat_group_v1(p_team uuid,p_to uuid,p_id uuid,p_body text,p_stamp text)
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); k text; old private.chat_dispatch_v1%rowtype; n bigint; stamp text;
begin
 if actor is null then raise exception 'Membership required' using errcode='42501'; end if;
 if p_id is null or p_to is null or p_stamp is null or p_stamp !~ '^[0-9a-f]{64}$'
  or p_body is null or char_length(btrim(p_body))>2000 or p_body !~ '[^[:space:]　]'
 then raise exception 'Invalid message' using errcode='22023'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('chat_dispatch_v1:'||p_id::text,0));
 select g.kind into k from private.chat_group_scope_v1(p_team,p_to,actor) g;
 if not found then raise exception 'Group reply unavailable' using errcode='42501'; end if;
 select * into old from private.chat_dispatch_v1 d where d.id=p_id;
 if found then
  return (old.team_id,old.author_id,old.scope,old.reply_to,old.body,old.audience_stamp)
   is not distinct from (p_team,actor,'group_reply'::text,p_to,btrim(p_body),p_stamp);
 end if;
 insert into private.chat_dispatch_v1(id,team_id,author_id,author_role,scope,reply_to,body,author_label,audience_stamp)
 values(p_id,p_team,actor,k,'group_reply',p_to,btrim(p_body),private.chat_dispatch_contact_label_v1(p_team,actor,k),p_stamp);
 insert into private.chat_dispatch_recipients_v1(message_id,user_id,role)
 select p_id,r.user_id,r.role from private.chat_group_recipients_v1(p_team,p_to,actor) r;
 select count(*),encode(sha256(convert_to(coalesce(string_agg(r.user_id::text||':'||r.role,',' order by r.user_id),''),'UTF8')),'hex')
 into n,stamp from private.chat_dispatch_recipients_v1 r where r.message_id=p_id;
 if stamp is distinct from p_stamp then raise exception 'Audience changed; confirm again' using errcode='40001'; end if;
 if n=0 then raise exception 'No eligible recipients' using errcode='22023'; end if;
 if not exists(select 1 from private.chat_group_scope_v1(p_team,p_to,actor) g where g.kind=k)
 then raise exception 'Group reply unavailable' using errcode='42501'; end if;
 return true;
end $$;

-- The discussion coach may withdraw a member's reply without erasing it.
create function public.withdraw_chat_group_reply_v1(p_team uuid,p_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid();
begin
 if actor is null or private.team_message_role_052(p_team,actor) is distinct from 'coach'
 then raise exception 'Coach access required' using errcode='42501'; end if;
 update private.chat_dispatch_v1 d set withdrawn_at=coalesce(d.withdrawn_at,clock_timestamp()),withdrawn_by=actor
 from private.chat_dispatch_v1 thread
 where d.team_id=p_team and d.id=p_id and d.scope='group_reply'
   and thread.id=d.reply_to and thread.team_id=p_team and thread.author_id=actor
   and private.team_message_role_052(p_team,actor)='coach';
 return found;
end $$;

-- History is limited to the send-time snapshot AND the recipient's current eligibility.
-- New joiners cannot see old scoped messages; reassignments never widen old audiences.
create function public.list_chat_dispatch_v1(p_team uuid,p_before timestamptz default null,p_cursor uuid default null)
returns table(id uuid, scope text, author_role text, mine boolean, body text, reply_to uuid, created_at timestamptz, can_reply boolean, author_label text, target_label text, can_group_reply boolean, can_withdraw boolean, withdrawn boolean)
language sql stable security definer set search_path='' as $$
 with actor as (select auth.uid() u,private.team_message_role_052(p_team,auth.uid()) role)
 select d.id,d.scope,d.author_role,d.author_id=a.u,case when d.withdrawn_at is null then d.body else 'コーチが投稿を取り下げました。' end,d.reply_to,d.created_at,
  coalesce(a.role in ('athlete','parent') and d.author_id<>a.u and d.reply_to is null
   and t.direct_chat_enabled and private.team_message_role_052(p_team,d.author_id)='coach',false),
  case when a.role='coach' and r.role='coach' then d.author_label end,
  case when a.role='coach' and d.author_id=a.u then d.target_label end,
  coalesce(d.discussion and private.team_message_role_052(p_team,d.author_id)='coach',false),
  coalesce(d.scope='group_reply' and a.role='coach' and thread.author_id=a.u and d.withdrawn_at is null,false),
  d.withdrawn_at is not null
 from private.chat_dispatch_v1 d
 join public.teams t on t.id=d.team_id
 cross join actor a
 left join private.chat_dispatch_recipients_v1 r on r.message_id=d.id and r.user_id=a.u
 left join private.chat_dispatch_v1 thread on thread.id=d.reply_to and thread.team_id=d.team_id
 where d.team_id=p_team and a.role is not null and
 ((d.scope<>'group_reply' and ((d.author_id=a.u and d.author_role=a.role) or
   (r.role=a.role and r.role=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,a.u))))
  or (d.scope='group_reply' and thread.discussion and
   ((a.role='coach' and thread.author_id=a.u and (r.role='coach' or d.author_id=a.u))
   or (a.role in ('athlete','parent')
    and (r.role=a.role or (d.author_id=a.u and d.author_role=a.role))
    and a.role=private.chat_dispatch_target_v1(thread.team_id,thread.scope,thread.subject,a.u)))))
 and ((p_before is null and p_cursor is null) or (d.created_at,d.id)<(p_before,p_cursor))
 order by d.created_at desc,d.id desc limit 31
$$;
-- Exact, read-only acknowledgement. No body, recipient list or information
-- about another user's message; a missing row does not authorize a new ID.
create function public.get_chat_dispatch_receipt_v1(p_team uuid,p_id uuid)
returns boolean language plpgsql stable security definer set search_path='' as $$
declare actor uuid:=auth.uid(); caller_kind text;
begin
 caller_kind:=private.team_message_role_052(p_team,actor);
 if actor is null or caller_kind is null then
  raise exception 'Membership required' using errcode='42501';
 end if;
 return exists(select 1 from private.chat_dispatch_v1 d
  where d.team_id=p_team and d.id=p_id and d.author_id=actor and d.author_role=caller_kind
  and (d.scope<>'group_reply' or exists(select 1 from private.chat_group_scope_v1(p_team,d.reply_to,actor) g where g.kind=caller_kind)));
end $$;
revoke all on function public.get_chat_dispatch_receipt_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.get_chat_dispatch_receipt_v1(uuid,uuid) to authenticated;
revoke all on function private.chat_dispatch_target_v1(uuid,text,uuid,uuid),private.chat_dispatch_recipients_v1(uuid,text,uuid,uuid),
 private.check_chat_dispatch_scope_v1(uuid,text,uuid),private.chat_dispatch_contact_label_v1(uuid,uuid,text),public.preview_chat_dispatch_v1(uuid,text,uuid),
 public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean),public.reply_chat_dispatch_v1(uuid,uuid,uuid,text),
 public.list_chat_dispatch_v1(uuid,timestamptz,uuid),public.list_chat_targets_v1(uuid,text,uuid),
 private.chat_group_scope_v1(uuid,uuid,uuid),private.chat_group_recipients_v1(uuid,uuid,uuid),
 public.preview_chat_group_v1(uuid,uuid),public.reply_chat_group_v1(uuid,uuid,uuid,text,text),
 public.withdraw_chat_group_reply_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.preview_chat_dispatch_v1(uuid,text,uuid),public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean),
 public.reply_chat_dispatch_v1(uuid,uuid,uuid,text),public.list_chat_dispatch_v1(uuid,timestamptz,uuid),
 public.list_chat_targets_v1(uuid,text,uuid),public.preview_chat_group_v1(uuid,uuid),
 public.reply_chat_group_v1(uuid,uuid,uuid,text,text),public.withdraw_chat_group_reply_v1(uuid,uuid) to authenticated;
commit;
