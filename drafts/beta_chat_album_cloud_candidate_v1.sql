-- Beta-only migration candidate. Do not execute in production.
begin;
do $$ begin
 if current_setting('sakura.beta_project_ref',true) is distinct from 'ueyiqauadzsghsvwchhj' then raise exception 'Explicit beta project selection required'; end if;
 if to_regclass('public.teams') is null or to_regprocedure('public.is_team_member(uuid)') is null or to_regprocedure('public.is_team_coach(uuid)') is null then raise exception 'Missing prerequisites'; end if;
end $$;
-- Schema-only rehearsal; deliberately no client access until policies are installed.


create table public.chat_rooms(
 id uuid primary key default gen_random_uuid(), team_id uuid not null references public.teams(id),
 name text not null, room_type text not null check(room_type in ('team','group','direct')),
 created_by uuid not null default auth.uid() references auth.users(id),
 archived boolean not null default false, created_at timestamptz not null default now(), unique(team_id,id));
create table public.chat_room_members(
 team_id uuid not null, room_id uuid not null, user_id uuid not null references auth.users(id),
 joined_at timestamptz not null default now(), primary key(team_id,room_id,user_id),
 foreign key(team_id,room_id) references public.chat_rooms(team_id,id) on delete cascade);
create table public.chat_messages(
 id uuid primary key default gen_random_uuid(), team_id uuid not null, room_id uuid not null,
 sender_id uuid not null default auth.uid() references auth.users(id),
 body text not null check(length(btrim(body)) between 1 and 10000),
 created_at timestamptz not null default now(), edited_at timestamptz, deleted_at timestamptz,
 unique(team_id,room_id,id), foreign key(team_id,room_id) references public.chat_rooms(team_id,id) on delete cascade);
create table public.team_albums(
 id uuid primary key default gen_random_uuid(), team_id uuid not null, room_id uuid not null,
 title text not null check(length(btrim(title)) between 1 and 200), description text, event_date date,
 created_by uuid not null default auth.uid() references auth.users(id), created_at timestamptz not null default now(),
 unique(team_id,id), foreign key(team_id,room_id) references public.chat_rooms(team_id,id));
create table public.album_media(
 id uuid primary key default gen_random_uuid(), team_id uuid not null, album_id uuid not null,
 media_type text not null check(media_type in ('photo','video')), storage_path text not null unique,
 thumbnail_path text, file_name text not null, file_size bigint not null check(file_size>0), caption text,
 uploaded_by uuid not null default auth.uid() references auth.users(id), created_at timestamptz not null default now(),
 foreign key(team_id,album_id) references public.team_albums(team_id,id));
alter table public.chat_rooms enable row level security;
alter table public.chat_room_members enable row level security;
alter table public.chat_messages enable row level security;
alter table public.team_albums enable row level security;
alter table public.album_media enable row level security;
revoke all on public.chat_rooms,public.chat_room_members,public.chat_messages,public.team_albums,public.album_media from public,anon,authenticated;
-- No storage objects or production records copied. Access policies and bucket follow separately.


-- Read access only; write RPCs and storage policies require separate review.


create function public.can_access_chat(p_team_id uuid,p_room_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and public.is_team_member(p_team_id)
 and exists(select 1 from public.chat_rooms r where r.team_id=p_team_id and r.id=p_room_id
 and (r.room_type='team' or exists(select 1 from public.chat_room_members m
 where m.team_id=p_team_id and m.room_id=p_room_id and m.user_id=auth.uid())))
$$;
revoke all on function public.can_access_chat(uuid,uuid) from public,anon;
grant execute on function public.can_access_chat(uuid,uuid) to authenticated;
create policy chat_rooms_read on public.chat_rooms for select to authenticated using(public.can_access_chat(team_id,id));
create policy chat_members_read on public.chat_room_members for select to authenticated using(public.can_access_chat(team_id,room_id));
create policy chat_messages_read on public.chat_messages for select to authenticated using(public.can_access_chat(team_id,room_id) and deleted_at is null);
create policy albums_member_read on public.team_albums for select to authenticated using(public.can_access_chat(team_id,room_id));
create policy album_media_member_read on public.album_media for select to authenticated using(exists(
 select 1 from public.team_albums a where a.team_id=album_media.team_id and a.id=album_media.album_id
 and public.can_access_chat(a.team_id,a.room_id)));
grant select on public.chat_rooms,public.chat_room_members,public.chat_messages,public.team_albums,public.album_media to authenticated;
-- Apply legacy_room_access_v1.sql after its private access helper is available.
-- No write privileges, storage access, or live database changes in this stage.


-- Isolated rehearsal only. Storage upload/delete policies and media RPCs follow separately.


alter table public.teams add column if not exists album_member_upload_enabled boolean not null default false;
alter table public.teams add column if not exists direct_chat_enabled boolean not null default false;
create function public.can_upload_album_media(p_team_id uuid,p_album_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.team_albums a join public.teams t on t.id=a.team_id
 join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
 where a.team_id=p_team_id and a.id=p_album_id and auth.uid() is not null
 and public.can_access_chat(a.team_id,a.room_id) and not r.archived and r.room_type<>'direct'
 and (public.is_team_coach(a.team_id) or t.album_member_upload_enabled))
$$;
create function public.can_delete_album_media(p_storage_path text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.album_media m join public.team_albums a on a.team_id=m.team_id and a.id=m.album_id
 where m.storage_path=p_storage_path and auth.uid() is not null and public.can_access_chat(a.team_id,a.room_id)
 and (m.uploaded_by=auth.uid() or public.is_team_coach(m.team_id)))
$$;
revoke all on function public.can_upload_album_media(uuid,uuid),public.can_delete_album_media(text) from public,anon;
grant execute on function public.can_upload_album_media(uuid,uuid),public.can_delete_album_media(text) to authenticated;
create policy chat_messages_send on public.chat_messages for insert to authenticated with check(
 sender_id=auth.uid() and public.can_access_chat(team_id,room_id)
 and exists(select 1 from public.chat_rooms r join public.teams t on t.id=r.team_id
 where r.team_id=chat_messages.team_id and r.id=chat_messages.room_id and not r.archived
 and (r.room_type<>'direct' or t.direct_chat_enabled)));
grant insert(team_id,room_id,body) on public.chat_messages to authenticated;
create policy albums_coach_insert on public.team_albums for insert to authenticated with check(
 public.is_team_coach(team_id) and created_by=auth.uid() and public.can_access_chat(team_id,room_id)
 and exists(select 1 from public.chat_rooms r where r.team_id=team_albums.team_id and r.id=team_albums.room_id
 and not r.archived and r.room_type<>'direct'));
create policy albums_coach_update on public.team_albums for update to authenticated
 using(public.is_team_coach(team_id) and public.can_access_chat(team_id,room_id))
 with check(public.is_team_coach(team_id) and public.can_access_chat(team_id,room_id));
grant insert(team_id,room_id,title,description,event_date),update(title,description,event_date) on public.team_albums to authenticated;
-- Do not grant direct media writes or deletes: object and metadata consistency must be tested first.


commit;
