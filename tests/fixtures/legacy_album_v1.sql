-- Minimal disposable model of legacy room and album access. No media or user exports.
create table public.chat_rooms(team_id uuid,id uuid,room_type text,archived boolean default false);
create table public.chat_room_members(team_id uuid,room_id uuid,user_id uuid);
create table public.team_albums(team_id uuid,id uuid,room_id uuid);
create table public.album_media(team_id uuid,album_id uuid,storage_path text,uploaded_by uuid);
create schema storage;
create table storage.objects(bucket_id text,name text);
grant usage on schema storage to authenticated;
grant select on public.team_albums,public.album_media,storage.objects to authenticated;
alter table public.team_albums enable row level security;
alter table public.album_media enable row level security;
alter table storage.objects enable row level security;

create function public.can_access_chat(p_team_id uuid,p_room_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_member(p_team_id) and exists(
   select from public.chat_rooms r where r.team_id=p_team_id and r.id=p_room_id
   and (r.room_type='team' or exists(
     select from public.chat_room_members m where m.team_id=p_team_id
     and m.room_id=p_room_id and m.user_id=auth.uid())))
$$;
create function public.can_upload_album_media(t uuid,album uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.team_albums a join public.teams tm on tm.id=a.team_id
   join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
   where a.team_id=t and a.id=album and auth.uid() is not null
     and public.can_access_chat(a.team_id,a.room_id) and not r.archived and r.room_type<>'direct'
     and (public.is_team_coach(a.team_id) or tm.album_member_upload_enabled))
$$;
create function public.can_delete_album_media(path text) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.album_media m join public.team_albums a
   on a.team_id=m.team_id and a.id=m.album_id where m.storage_path=path
   and auth.uid() is not null and public.can_access_chat(a.team_id,a.room_id)
   and (m.uploaded_by=auth.uid() or public.is_team_coach(m.team_id)))
$$;
revoke all on function public.can_access_chat(uuid,uuid),public.can_upload_album_media(uuid,uuid),
 public.can_delete_album_media(text) from public,anon;
grant execute on function public.can_access_chat(uuid,uuid),public.can_upload_album_media(uuid,uuid),
 public.can_delete_album_media(text) to authenticated;

create policy album_read on public.team_albums for select to authenticated
 using(public.can_access_chat(team_id,room_id));
create policy media_read on public.album_media for select to authenticated using(exists(
 select from public.team_albums a where a.team_id=album_media.team_id and a.id=album_media.album_id
 and public.can_access_chat(a.team_id,a.room_id)));
create policy storage_read on storage.objects for select to authenticated using(
 bucket_id='sakura-albums' and exists(select from public.album_media m join public.team_albums a
 on a.team_id=m.team_id and a.id=m.album_id where m.storage_path=objects.name
 and public.can_access_chat(a.team_id,a.room_id)));

-- Legacy notification references use message IDs, not room IDs.
create table public.chat_messages(id uuid primary key,team_id uuid,room_id uuid,deleted_at timestamptz);
create function public.mark_all_notifications_read(p_team_id uuid)
returns integer language plpgsql security definer set search_path='' as $$
declare n integer;
begin
 if auth.uid() is null or not public.is_team_member(p_team_id) then raise exception 'Access denied'; end if;
 update public.notifications set read_at=now()
 where team_id=p_team_id and user_id=auth.uid() and read_at is null;
 get diagnostics n=row_count;
 return n;
end $$;
revoke all on function public.mark_all_notifications_read(uuid) from public,anon;
grant execute on function public.mark_all_notifications_read(uuid) to authenticated;
