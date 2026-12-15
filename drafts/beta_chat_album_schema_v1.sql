-- Schema-only rehearsal; deliberately no client access until policies are installed.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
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
commit;
