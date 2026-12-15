-- 検証用モデル: アルバムのメディアと保護者同意の関係だけを再現する。
-- 本番の列構成・制約・関数本体は未照合。架空データのみ。本番へ適用しない。
create role anon;
create role authenticated;
create schema auth;
grant usage on schema auth to anon,authenticated;
create function auth.uid() returns uuid language sql stable as $$
 select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid
$$;
create table public.teams(id uuid primary key,name text,album_member_upload_enabled boolean default false);
create table public.team_members(team_id uuid,user_id uuid,role text);
create table public.athletes(id uuid,team_id uuid,status text,name text);
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid);
create table public.chat_rooms(team_id uuid,id uuid,room_type text,archived boolean default false);
create table public.chat_room_members(team_id uuid,room_id uuid,user_id uuid);
create table public.team_albums(team_id uuid,id uuid,room_id uuid);
-- athlete_id は写る対象の選手。同意は選手ごとに1行。
create table public.album_media(team_id uuid,album_id uuid,storage_path text,uploaded_by uuid,athlete_id uuid);
create table public.media_consents(team_id uuid,athlete_id uuid,revoked_at timestamptz);
create schema storage;
create table storage.objects(bucket_id text,name text);

grant usage on schema storage to authenticated;
grant select on public.teams,public.team_members,public.athletes,public.parent_links,
  public.chat_rooms,public.chat_room_members,public.team_albums,public.album_media,
  public.media_consents,storage.objects to authenticated;
alter table public.team_albums enable row level security;
alter table public.album_media enable row level security;
alter table public.media_consents enable row level security;
alter table storage.objects enable row level security;

create function public.is_team_member(p_team_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.team_members m
   where m.team_id=p_team_id and m.user_id=auth.uid() and m.role in ('coach','athlete','parent'))
$$;
create function public.is_team_coach(p_team_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.team_members m
   where m.team_id=p_team_id and m.user_id=auth.uid() and m.role='coach')
$$;
create function public.is_linked_parent(p_team_id uuid,p_athlete_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.parent_links l join public.athletes a
   on a.id=l.athlete_id and a.team_id=l.team_id
   where l.team_id=p_team_id and l.athlete_id=p_athlete_id
     and l.parent_user_id=auth.uid() and a.status='active')
$$;
create function public.can_access_chat(p_team_id uuid,p_room_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_member(p_team_id) and exists(
   select from public.chat_rooms r where r.team_id=p_team_id and r.id=p_room_id
   and (r.room_type='team' or exists(
     select from public.chat_room_members m
     where m.team_id=p_team_id and m.room_id=p_room_id and m.user_id=auth.uid())))
$$;
-- 同意行が無い場合も「未同意」として扱う（未成年者の既定は非公開）。
create function public.media_consent_active(p_team_id uuid,p_athlete_id uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from public.media_consents c
   where c.team_id=p_team_id and c.athlete_id=p_athlete_id and c.revoked_at is null)
$$;
-- 同意が撤回されたメディアは、その選手に紐付く保護者にも見せない。コーチは管理のため閲覧できる。
create function public.can_read_album_media(p_team_id uuid,p_album_id uuid,p_athlete_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select from public.team_albums a join public.chat_rooms r
   on r.team_id=a.team_id and r.id=a.room_id
   where a.team_id=p_team_id and a.id=p_album_id and not r.archived
     and (public.is_team_coach(p_team_id)
       or (public.can_access_chat(p_team_id,a.room_id)
         and public.is_linked_parent(p_team_id,p_athlete_id)
         and public.media_consent_active(p_team_id,p_athlete_id))))
$$;
create function public.can_upload_album_media(p_team_id uuid,p_album_id uuid,p_athlete_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select from public.team_albums a join public.teams tm on tm.id=a.team_id
   join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
   where a.team_id=p_team_id and a.id=p_album_id and not r.archived and r.room_type<>'direct'
     and public.media_consent_active(p_team_id,p_athlete_id)
     and (public.is_team_coach(p_team_id)
       or (tm.album_member_upload_enabled
         and public.is_linked_parent(p_team_id,p_athlete_id))))
$$;

create policy album_read on public.team_albums for select to authenticated using (
  public.is_team_member(team_id) and public.can_access_chat(team_id,room_id));
create policy media_read on public.album_media for select to authenticated using (
  public.can_read_album_media(team_id,album_id,athlete_id));
create policy consent_read on public.media_consents for select to authenticated using (
  public.is_team_coach(team_id) or public.is_linked_parent(team_id,athlete_id));
create policy object_read on storage.objects for select to authenticated using (
  bucket_id='sakura-albums' and exists(
    select from public.album_media m
    where m.storage_path=name and public.can_read_album_media(m.team_id,m.album_id,m.athlete_id)));

revoke all on function public.can_access_chat(uuid,uuid),public.can_read_album_media(uuid,uuid,uuid),
  public.can_upload_album_media(uuid,uuid,uuid),public.media_consent_active(uuid,uuid)
  from public,anon;
grant execute on function public.can_access_chat(uuid,uuid),public.can_read_album_media(uuid,uuid,uuid),
  public.can_upload_album_media(uuid,uuid,uuid),public.media_consent_active(uuid,uuid) to authenticated;
