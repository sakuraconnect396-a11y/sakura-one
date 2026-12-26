-- ISOLATED CANDIDATE ONLY: after run_beta_chat_album_v1.sql and roster relations.
-- Not a release migration. Never run on actual beta or production.
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
 then raise exception 'Isolated restore required'; end if;
end $$;

-- Explicit internal consent per identified, currently active athlete and guardian.
-- No default consent, no inferred age, no external distribution. A guardianless
-- participant is held until a separately verified adult/no-guardian workflow exists.
create table private.album_internal_consent_v2(
 team_id uuid not null, athlete_id uuid not null, actor_id uuid not null references auth.users(id) on delete cascade,
 media_type text not null check(media_type in ('photo','video')),
 allowed boolean not null, revision bigint not null check(revision>0),
 primary key(team_id,athlete_id,actor_id,media_type),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id)
);
alter table public.album_media add unique(team_id,id);
create table private.album_media_subjects_v2(
 team_id uuid not null, media_id uuid not null, athlete_id uuid not null,
 -- Exact private snapshot, not a caller-supplied or hash-only assertion.
 consent_snapshot jsonb not null,
 primary key(team_id,media_id,athlete_id),
 foreign key(team_id,media_id) references public.album_media(team_id,id) on delete cascade,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id)
);
alter table private.album_internal_consent_v2 enable row level security;
alter table private.album_media_subjects_v2 enable row level security;
revoke all on private.album_internal_consent_v2,private.album_media_subjects_v2 from public,anon,authenticated;

create function private.album_active_member_v2(t uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and exists(
  select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and (
   m.role='coach' or (m.role='athlete' and exists(select 1 from public.athletes a
     where a.team_id=t and a.user_id=m.user_id and a.status='active'))
   or (m.role='parent' and exists(select 1 from public.parent_links l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
     where l.team_id=t and l.parent_user_id=m.user_id and a.status='active'))))
$$;
create function private.album_scope_v2(t uuid,al uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select private.album_active_member_v2(t) and exists(
 select 1 from public.team_albums a join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
 where a.team_id=t and a.id=al and not r.archived and r.room_type<>'direct'
 and public.can_access_chat(t,r.id))
$$;

-- Current athlete and exact current guardian roster with independent revisions.
-- An unlink/add/relink, withdrawal/regrant, role revocation or athlete suspension
-- invalidates the frozen per-media consent; regrant never silently republishes.
create function private.album_subject_snapshot_v2(t uuid,a uuid,k text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare owner_id uuid; guardians uuid[]; result jsonb;
begin
 if k is null or k not in ('photo','video') then return null; end if;
 select x.user_id into owner_id from public.athletes x where x.team_id=t and x.id=a and x.status='active';
 if owner_id is null or not exists(select 1 from public.team_members m where m.team_id=t and m.user_id=owner_id and m.role='athlete') then return null; end if;
 select array_agg(distinct l.parent_user_id order by l.parent_user_id) into guardians from public.parent_links l where l.team_id=t and l.athlete_id=a;
 if coalesce(cardinality(guardians),0)=0 or owner_id=any(guardians) or exists(
  select 1 from unnest(guardians) g(u) where not exists(select 1 from public.team_members m where m.team_id=t and m.user_id=g.u and m.role='parent')
 ) then return null; end if;
 if exists(select 1 from unnest(array_prepend(owner_id,guardians)) g(u) where not exists(
  select 1 from private.album_internal_consent_v2 c where c.team_id=t and c.athlete_id=a and c.actor_id=g.u and c.media_type=k and c.allowed
 )) then return null; end if;
 select jsonb_build_object('kind',k,'owner',owner_id,'guardians',to_jsonb(guardians),'revisions',
  (select jsonb_agg(jsonb_build_array(c.actor_id,c.revision) order by c.actor_id)
   from private.album_internal_consent_v2 c where c.team_id=t and c.athlete_id=a and c.media_type=k and c.actor_id=any(array_prepend(owner_id,guardians))))
 into result;return result;
end $$;

create function public.set_album_internal_consent_v2(t uuid,a uuid,k text,allow_value boolean)
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid();
begin
 if actor is null or k is null or k not in ('photo','video') or allow_value is null then
  raise exception 'Access denied' using errcode='42501';end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('album-consent-v2:'||t::text,0));
 if not exists(select 1 from public.athletes x where x.team_id=t and x.id=a and (not allow_value or x.status='active') and (
  (x.user_id=actor and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=actor and m.role='athlete'))
  or (exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=actor)
    and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=actor and m.role='parent'))))
 then raise exception 'Access denied' using errcode='42501';end if;
 insert into private.album_internal_consent_v2(team_id,athlete_id,actor_id,media_type,allowed,revision) values(t,a,actor,k,allow_value,1)
 on conflict(team_id,athlete_id,actor_id,media_type) do update set allowed=excluded.allowed,
  revision=case when album_internal_consent_v2.allowed is distinct from excluded.allowed then album_internal_consent_v2.revision+1 else album_internal_consent_v2.revision end;
 return allow_value;
end $$;
revoke all on function public.set_album_internal_consent_v2(uuid,uuid,text,boolean) from public,anon,authenticated;
grant execute on function public.set_album_internal_consent_v2(uuid,uuid,text,boolean) to authenticated;

-- Invalidate old snapshots even if the same links or active status are
-- restored later. These triggers operate on consent only in this fixture.
create function private.album_invalidate_subject_v2() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if tg_table_name='athletes' then
  if old.status is not distinct from new.status and old.user_id is not distinct from new.user_id then return new;end if;
  update private.album_internal_consent_v2 set allowed=false,revision=revision+1 where team_id=old.team_id and athlete_id=old.id;
  return new;
 end if;
 if tg_op='UPDATE' and (old.team_id,old.athlete_id,old.parent_user_id) is not distinct from (new.team_id,new.athlete_id,new.parent_user_id) then return new;end if;
 if tg_op in ('DELETE','UPDATE') then
  update private.album_internal_consent_v2 set allowed=false,revision=revision+1 where team_id=old.team_id and athlete_id=old.athlete_id;
 end if;
 if tg_op in ('INSERT','UPDATE') then
  update private.album_internal_consent_v2 set allowed=false,revision=revision+1 where team_id=new.team_id and athlete_id=new.athlete_id;
 end if;
 if tg_op='DELETE' then return old;end if;return new;
end $$;
create function private.album_invalidate_actor_v2() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if tg_op='UPDATE' and (old.team_id,old.user_id,old.role) is not distinct from (new.team_id,new.user_id,new.role) then return new;end if;
 if tg_op in ('DELETE','UPDATE') then
  if old.role in ('athlete','parent') then update private.album_internal_consent_v2 set allowed=false,revision=revision+1 where team_id=old.team_id and actor_id=old.user_id;end if;
 end if;
 if tg_op in ('INSERT','UPDATE') then
  if new.role in ('athlete','parent') then update private.album_internal_consent_v2 set allowed=false,revision=revision+1 where team_id=new.team_id and actor_id=new.user_id;end if;
 end if;
 if tg_op='DELETE' then return old;end if;return new;
end $$;
revoke all on function private.album_invalidate_subject_v2(),private.album_invalidate_actor_v2() from public,anon,authenticated;
create trigger album_consent_subject_status_v2 after update of status,user_id on public.athletes for each row execute function private.album_invalidate_subject_v2();
create trigger album_consent_subject_link_v2 after insert or update or delete on public.parent_links for each row execute function private.album_invalidate_subject_v2();
create trigger album_consent_member_role_v2 after insert or update or delete on public.team_members for each row execute function private.album_invalidate_actor_v2();

create function private.album_media_consent_current_v2(t uuid,mid uuid,k text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from private.album_media_subjects_v2 s where s.team_id=t and s.media_id=mid)
 and not exists(select 1 from private.album_media_subjects_v2 s where s.team_id=t and s.media_id=mid
 and private.album_subject_snapshot_v2(s.team_id,s.athlete_id,k) is distinct from s.consent_snapshot)
$$;

-- Coaches/active athletes are internal team/room viewers; a parent defaults
-- to media tagging at least one currently linked active child. No role
-- inferred by UI; a separate coach/athlete role may independently authorize.
create function private.album_media_actor_scope_v2(t uuid,al uuid,mid uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select private.album_scope_v2(t,al) and (
 exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and
  (m.role='coach' or (m.role='athlete' and exists(select 1 from public.athletes a
   where a.team_id=t and a.user_id=m.user_id and a.status='active'))))
 or exists(select 1 from public.team_members m join public.parent_links l on l.team_id=m.team_id and l.parent_user_id=m.user_id
  join private.album_media_subjects_v2 s on s.team_id=l.team_id and s.athlete_id=l.athlete_id
  join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
  where m.team_id=t and m.user_id=auth.uid() and m.role='parent' and a.status='active' and s.media_id=mid))
$$;
create function private.album_media_visible_v2(t uuid,al uuid,mid uuid,k text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.album_media m where m.team_id=t and m.album_id=al and m.id=mid and m.media_type=k) and private.album_media_actor_scope_v2(t,al,mid) and private.album_media_consent_current_v2(t,mid,k)
$$;
revoke all on function private.album_active_member_v2(uuid),private.album_scope_v2(uuid,uuid),private.album_subject_snapshot_v2(uuid,uuid,text),private.album_media_consent_current_v2(uuid,uuid,text),private.album_media_actor_scope_v2(uuid,uuid,uuid),private.album_media_visible_v2(uuid,uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.album_scope_v2(uuid,uuid),private.album_media_visible_v2(uuid,uuid,uuid,text) to authenticated;
create policy album_active_scope_guard_v2 on public.team_albums as restrictive for select to authenticated using(private.album_scope_v2(team_id,id));
create policy album_active_insert_guard_v2 on public.team_albums as restrictive for insert to authenticated with check(private.album_active_member_v2(team_id));
-- NOTE: INSERT guard must be callable by the authenticated role.
grant execute on function private.album_active_member_v2(uuid) to authenticated;
create policy album_subject_consent_guard_v2 on public.album_media as restrictive for select to authenticated
 using(private.album_media_visible_v2(team_id,album_id,id,media_type));
-- No client-signed URL: otherwise a previously issued URL may survive consent withdrawal.
-- Future worker must check actor, scope, frozen subject consent and object version
-- before and after reading bytes. Never issue unrestricted URLs.
create policy album_no_direct_storage_read_v2 on storage.objects as restrictive for select to public using(bucket_id<>'sakura-albums');

-- Service candidate only. Old untagged reserve remains not executable by client;
-- old untagged rows never satisfy the new restrictive guard or finalization.
create function private.reserve_album_with_subjects_v2(t uuid,al uuid,k text,file_label text,bytes bigint,subjects uuid[],attested boolean)
returns jsonb language plpgsql security definer set search_path='' as $$
declare mid uuid:=gen_random_uuid(); a uuid; snap jsonb; path text;
begin
 if auth.uid() is null or not private.album_scope_v2(t,al) or not coalesce(public.can_upload_album_media(t,al),false) then
  raise exception 'Access denied' using errcode='42501';end if;
 if attested is distinct from true or subjects is null or cardinality(subjects) not between 1 and 100
  or array_position(subjects,null) is not null or cardinality(subjects)<>(select count(distinct v) from unnest(subjects) u(v))
  or k is null or k not in ('photo','video') or bytes is null or bytes not between 1 and 20971520
  or file_label is null or length(btrim(file_label)) not between 1 and 255
 then raise exception 'Invalid media metadata' using errcode='22023';end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('album-consent-v2:'||t::text,0));
 path:=t::text||'/'||al::text||'/'||mid::text;
 -- Do not retain caller-provided original filename (may contain personal data).
 insert into public.album_media(id,team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by,upload_state)
 values(mid,t,al,k,path,case when k='photo' then 'photo' else 'video' end,bytes,auth.uid(),'pending');
 foreach a in array subjects loop
  snap:=private.album_subject_snapshot_v2(t,a,k);
  if snap is null then raise exception 'Subject consent unavailable' using errcode='42501';end if;
  insert into private.album_media_subjects_v2(team_id,media_id,athlete_id,consent_snapshot) values(t,mid,a,snap);
 end loop;
 if not private.album_media_visible_v2(t,al,mid,k) then raise exception 'Access denied' using errcode='42501';end if;
 return jsonb_build_object('id',mid,'path',path);
end $$;
revoke all on function private.reserve_album_with_subjects_v2(uuid,uuid,text,text,bigint,uuid[],boolean) from public,anon,authenticated;

-- Replace the isolated trusted finalize path so legacy untagged pending
-- reservations or consent changes cannot be marked ready even by a coach.
create or replace function private.finalize_album_upload_v1(p_id uuid,p_verified_user uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.album_media%rowtype; obj jsonb;
begin
 if auth.uid() is null or auth.uid() is distinct from p_verified_user then
  raise exception 'Access denied' using errcode='42501';end if;
 select * into m from public.album_media where id=p_id;
 if not found then raise exception 'Access denied' using errcode='42501';end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('album-consent-v2:'||m.team_id::text,0));
 select * into m from public.album_media where id=p_id for update;
 if not found or m.uploaded_by is distinct from p_verified_user or
 not coalesce(public.can_upload_album_media(m.team_id,m.album_id),false) or
 not private.album_media_visible_v2(m.team_id,m.album_id,m.id,m.media_type) then raise exception 'Access denied' using errcode='42501';end if;
 if m.upload_state='ready' then return true; end if;
 if m.upload_state<>'pending' or m.created_at<now()-interval '24 hours' then return false;end if;
 select metadata into obj from storage.objects where bucket_id='sakura-albums' and name=m.storage_path;
 if not found or obj is null or coalesce(obj->>'size','') !~ '^[0-9]{1,15}$' then return false;end if;
 if (obj->>'size')::bigint<>m.file_size then return false;end if;
 if not coalesce(case m.media_type when 'photo' then obj->>'mimetype' in ('image/jpeg','image/png','image/webp','image/heic','image/heif') when 'video' then obj->>'mimetype' in ('video/mp4','video/quicktime') else false end,false) then return false;end if;
 if not private.album_media_visible_v2(m.team_id,m.album_id,m.id,m.media_type) then return false;end if;
 update public.album_media set upload_state='ready' where id=p_id and upload_state='pending';
 return found;
end $$;
revoke all on function private.finalize_album_upload_v1(uuid,uuid) from public,anon,authenticated;
-- A withdrawn subject must not prevent authorized removal/cleanup. Active
-- staff or the still-eligible original uploader can request deletion without preview.
create or replace function public.can_delete_album_media(p_storage_path text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.album_media m where m.storage_path=p_storage_path and private.album_scope_v2(m.team_id,m.album_id)
 and (m.uploaded_by=auth.uid() or public.is_team_coach(m.team_id)))
$$;
revoke all on function public.can_delete_album_media(text) from public,anon;
grant execute on function public.can_delete_album_media(text) to authenticated;
commit;
