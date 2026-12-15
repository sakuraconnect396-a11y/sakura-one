-- 0.52 team-wide chat only; old room messages are not copied.
-- Apply after team_polls_052.sql (shared active membership predicate).
begin;
create table private.team_messages_052 (
  id uuid primary key,
  team_id uuid not null references public.teams(id),
  author_id uuid not null references auth.users(id),
  author_role text not null check (author_role in ('coach','athlete','parent')),
  author_label text not null check (char_length(author_label)<=40),
  body text not null check (char_length(body)<=2000 and body ~ '[^[:space:]　]'),
  revision integer not null default 1,
  sent_at timestamptz not null default clock_timestamp(),
  archived boolean not null default false
);
create index team_messages_052_active_order on private.team_messages_052(team_id,sent_at desc,id desc) where not archived;
alter table private.team_messages_052 enable row level security;
revoke all on private.team_messages_052 from public, anon, authenticated;

create function private.team_messages_list_052(t uuid,cutoff timestamptz,cursor_id uuid)
returns jsonb language sql stable security definer set search_path='' as $$
 select coalesce(jsonb_agg(jsonb_build_object(
   'id',m.id,'role',m.author_role,'label',m.author_label,'body',m.body,
   'mine',m.author_id=auth.uid(),'revision',m.revision,'sentAt',m.sent_at
 ) order by m.sent_at desc,m.id desc),'[]'::jsonb)
 from (
   select * from private.team_messages_052
   where team_id=t and not archived and private.team_poll_access_052(t,auth.uid())
    and ((cutoff is null and cursor_id is null) or (sent_at,id)<(cutoff,cursor_id))
   order by sent_at desc,id desc limit 31
 ) m
$$;

create function private.team_message_role_052(t uuid,u uuid) returns text
language sql stable security invoker set search_path='' as $$
   select m.role::text from public.team_members m where m.team_id=t and m.user_id=u and (
     m.role='coach' or (m.role='athlete' and exists (
       select 1 from public.athletes a where a.team_id=t and a.user_id=u and a.status='active'
     )) or (m.role='parent' and exists (
       select 1 from public.parent_links l join public.athletes a on (a.team_id,a.id)=(l.team_id,l.athlete_id)
       where l.team_id=t and l.parent_user_id=u and a.status='active'
     ))
   )
   order by case m.role when 'coach' then 0 when 'athlete' then 1 else 2 end limit 1;
$$;
revoke all on function private.team_message_role_052(uuid,uuid) from public,anon,authenticated;

create function private.team_messages_write_052(t uuid,mid uuid,action text,text_body text,label text,expected integer)
returns boolean language plpgsql security definer set search_path='' as $$
declare u uuid:=auth.uid(); author text; owner_id uuid; inserted boolean;
begin
 if not private.team_poll_access_052(t,u) then
   raise exception 'Membership required' using errcode='42501';
 end if;
 if mid is null or action is null or action not in ('send','edit','archive')
     or (action<>'send' and (expected is null or expected<=0))
     or (action<>'archive' and (text_body is null or char_length(btrim(text_body))>2000 or text_body !~ '[^[:space:]　]'))
     or (action='send' and (expected is not null or label is null or (label<>'' and label !~ '[^[:space:]　]') or char_length(btrim(label))>40 or label ~ '[[:cntrl:]]'))
 then raise exception 'Invalid chat change' using errcode='22023';
 end if;
 if action='send' then
   author:=private.team_message_role_052(t,u);
   if author is null then
     raise exception 'Membership required' using errcode='42501';
   end if;
   insert into private.team_messages_052(id,team_id,author_id,author_role,author_label,body)
   values(mid,t,u,author,btrim(label),btrim(text_body)) on conflict(id) do nothing;
   inserted:=found;
   -- The user may still belong to the team under a different role after a lock wait.
   if private.team_message_role_052(t,u) is distinct from author then
     raise exception 'Membership changed' using errcode='42501';
   end if;
   return inserted or exists (
     select 1 from private.team_messages_052 m where m.id=mid and m.team_id=t and m.author_id=u
       and not m.archived and m.revision=1 and m.body=btrim(text_body) and m.author_label=btrim(label)
   );
 end if;
 if action='edit' then
   update private.team_messages_052 set body=btrim(text_body),revision=revision+1
     where id=mid and team_id=t and author_id=u and not archived and revision=expected;
 else
   update private.team_messages_052 set archived=true,revision=revision+1
     where id=mid and team_id=t and (author_id=u or public.is_team_coach(t))
       and not archived and revision=expected returning author_id into owner_id;
 end if;
 if not found then return false; end if;
 if not private.team_poll_access_052(t,u)
    or (action='archive' and owner_id<>u and not coalesce(public.is_team_coach(t),false)) then
   raise exception 'Membership changed' using errcode='42501';
 end if;
 return true;
end;
$$;

create function public.team_messages_list_052(p_team uuid,p_before timestamptz default null,p_cursor uuid default null)
returns jsonb language sql stable security invoker set search_path='' as $$
 select private.team_messages_list_052(p_team,p_before,p_cursor)
$$;
create function public.team_messages_write_052(p_team uuid,p_id uuid,p_action text,p_body text default null,
 p_label text default null,p_revision integer default null) returns boolean language sql security invoker set search_path='' as $$
 select private.team_messages_write_052(p_team,p_id,p_action,p_body,p_label,p_revision)
$$;
revoke all on function private.team_messages_list_052(uuid,timestamptz,uuid),public.team_messages_list_052(uuid,timestamptz,uuid),
 private.team_messages_write_052(uuid,uuid,text,text,text,integer),public.team_messages_write_052(uuid,uuid,text,text,text,integer)
 from public,anon,authenticated;
grant execute on function private.team_messages_list_052(uuid,timestamptz,uuid),public.team_messages_list_052(uuid,timestamptz,uuid),
 private.team_messages_write_052(uuid,uuid,text,text,text,integer),public.team_messages_write_052(uuid,uuid,text,text,text,integer)
 to authenticated;
commit;
