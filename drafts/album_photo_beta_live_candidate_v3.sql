-- New independent album schema for the CURRENT beta catalog, NOT an application migration.
-- Isolated exact-catalog rehearsal only. Do not execute on live as-is.
-- Private tables; service-only dispatcher. The trusted Edge validates JWT and
-- actual JPEG bytes, and invokes each operation with its verified actor/session.
begin;
do $$ begin
 if current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
 then raise exception 'Isolated fixture required';end if;
 if to_regclass('public.team_albums') is not null or to_regclass('public.album_media') is not null
 or to_regclass('private.album_photo_media_v3') is not null
 or exists(select 1 from storage.buckets where id='sakura-album-photos-v3')
 then raise exception 'Album catalog requires independent review';end if;
end $$;
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types,versioning_status)
values('sakura-album-photos-v3','sakura-album-photos-v3',false,1048576,array['image/jpeg'],'DISABLED');
create policy album_photo_store_read_guard_v3 on storage.objects as restrictive for select to public using(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_insert_guard_v3 on storage.objects as restrictive for insert to public with check(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_update_guard_v3 on storage.objects as restrictive for update to public using(bucket_id<>'sakura-album-photos-v3') with check(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_delete_guard_v3 on storage.objects as restrictive for delete to public using(bucket_id<>'sakura-album-photos-v3');
create table private.album_photo_gate_v3(singleton boolean primary key default true check(singleton),enabled boolean not null default false);
insert into private.album_photo_gate_v3 default values;
create table private.album_photo_albums_v3(
 team_id uuid not null references public.teams(id),id uuid not null default gen_random_uuid(),
 title text not null check(length(btrim(title)) between 1 and 80),
 created_by uuid not null,request_id uuid not null,created_at timestamptz not null default now(),
 primary key(team_id,id),unique(team_id,created_by,request_id)
);
create table private.album_photo_media_v3(
 id uuid primary key default gen_random_uuid(),team_id uuid not null,album_id uuid not null,
 uploader uuid not null,request_id uuid not null,created_at timestamptz not null default now(),
 byte_size integer not null check(byte_size between 1 and 1048576),
 content_sha256 text not null check(content_sha256 ~ '^[0-9a-f]{64}$'),
 storage_path text generated always as(team_id::text||'/'||album_id::text||'/'||id::text||'.jpg') stored,
 state text not null default 'pending' check(state in ('pending','ready','withdrawn','expired')),
 upload_started_at timestamptz,object_version text,withdrawn_at timestamptz,withdrawn_by uuid,
 quota_released boolean not null default false,
 unique(team_id,album_id,uploader,request_id),unique(storage_path),
 foreign key(team_id,album_id) references private.album_photo_albums_v3(team_id,id),
 check(state<>'ready' or (object_version is not null and upload_started_at is not null)),
 check(state<>'withdrawn' or (withdrawn_at is not null and withdrawn_by is not null and object_version is not null)),
 check(not quota_released or ((state='expired' and upload_started_at is null and object_version is null) or state='withdrawn'))
);
create index album_photo_page_v3 on private.album_photo_media_v3(team_id,album_id,created_at desc,id desc) where state='ready';
create table private.album_photo_month_v3(month_start date primary key,requests integer not null default 0,uploads integer not null default 0,downloads integer not null default 0);
create table private.album_photo_actor_day_v3(actor uuid not null,day date not null,requests integer not null default 0,uploads integer not null default 0,downloads integer not null default 0,primary key(actor,day));
alter table private.album_photo_gate_v3 enable row level security;
alter table private.album_photo_albums_v3 enable row level security;
alter table private.album_photo_media_v3 enable row level security;
alter table private.album_photo_month_v3 enable row level security;
alter table private.album_photo_actor_day_v3 enable row level security;
revoke all on private.album_photo_gate_v3,private.album_photo_albums_v3,private.album_photo_media_v3,private.album_photo_month_v3,private.album_photo_actor_day_v3 from public,anon,authenticated,service_role;
create function private.album_photo_scope_v3(actor uuid,sess uuid,t uuid,write_access boolean)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from private.album_photo_gate_v3 where singleton and enabled)
 and exists(select 1 from storage.buckets b where b.id='sakura-album-photos-v3' and b.public is false and b.versioning_status='DISABLED' and b.file_size_limit=1048576 and b.allowed_mime_types=array['image/jpeg'])
 and actor is not null and sess is not null and t is not null
 and exists(select 1 from auth.sessions s where s.user_id=actor and s.id=sess and (s.not_after is null or s.not_after>now()))
 and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=actor and (
 m.role='coach' or (write_access is false and (
 (m.role='athlete' and exists(select 1 from public.athletes a where a.team_id=t and a.user_id=actor and a.status='active'))
 or (m.role='parent' and exists(select 1 from public.parent_links l join public.athletes a on a.id=l.athlete_id and a.team_id=l.team_id where l.team_id=t and l.parent_user_id=actor and a.status='active'))
 ))))
$$;
create function private.album_photo_rate_v3(actor uuid,sess uuid,t uuid,action text)
returns boolean language plpgsql security definer set search_path='' as $$
declare m date:=date_trunc('month',now() at time zone 'UTC')::date;d date:=(now() at time zone 'UTC')::date; up int;down int;g private.album_photo_month_v3%rowtype;a private.album_photo_actor_day_v3%rowtype;
begin
 if action is null or action not in ('albums','list','download','create','upload','remove','capacity') or not private.album_photo_scope_v3(actor,sess,t,action in ('create','upload','remove','capacity')) then return false;end if;
 up:=case when action='upload' then 1 else 0 end;down:=case when action='download' then 1 else 0 end;
 perform pg_catalog.pg_advisory_xact_lock(741852,7);
 if not private.album_photo_scope_v3(actor,sess,t,action in ('create','upload','remove','capacity')) then return false;end if;
 insert into private.album_photo_month_v3(month_start) values(m) on conflict do nothing;
 select * into g from private.album_photo_month_v3 where month_start=m for update;
 if g.requests>=3000 or g.uploads+up>100 or g.downloads+down>500 then return false;end if;
 insert into private.album_photo_actor_day_v3(actor,day) values(actor,d) on conflict do nothing;
 select * into a from private.album_photo_actor_day_v3 x where x.actor=album_photo_rate_v3.actor and x.day=d for update;
 if a.requests>=120 or a.uploads+up>20 or a.downloads+down>60 then return false;end if;
 update private.album_photo_month_v3 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where month_start=m;
 update private.album_photo_actor_day_v3 x set requests=requests+1,uploads=uploads+up,downloads=downloads+down where x.actor=album_photo_rate_v3.actor and x.day=d;
 return true;
end $$;
-- Scope is deliberately team-wide. No target-person tags, no location-group
-- publication or external sharing. All fields in get/list are safe for UI.
create function public.album_photo_dispatch_v3(op text,actor uuid,sess uuid,t uuid,al uuid,args jsonb)
returns jsonb language plpgsql security definer set search_path='' as $$
declare m private.album_photo_media_v3%rowtype; a private.album_photo_albums_v3%rowtype;
 rid uuid;mid uuid;sz int;sha text;ver text;title text;before_ts timestamptz;before_id uuid;
 obj jsonb;v text;object_count bigint;g bigint;tb bigint;out_rows jsonb;last_row jsonb;
begin
 if op is null or args is null or jsonb_typeof(args)<>'object' or length(args::text)>4096
 or op not in ('ready','rate','albums','create','list','capacity','reserve','begin','finalize','object','upload_metadata','delete_probe','withdraw','release','expire')
 then raise exception 'Unavailable' using errcode='42501';end if;
 if not private.album_photo_scope_v3(actor,sess,t,op in ('create','capacity','reserve','begin','finalize','upload_metadata','delete_probe','withdraw','release','expire')) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='ready' then
  return jsonb_build_object('available',true,'canManage',private.album_photo_scope_v3(actor,sess,t,true));
 elsif op='rate' then
  return to_jsonb(private.album_photo_rate_v3(actor,sess,t,args->>'action'));
 elsif op='albums' then
  select coalesce(jsonb_agg(to_jsonb(x) order by x.created_at desc,x.id desc),'[]') into out_rows from
   (select ar.id,ar.team_id,ar.title,ar.created_at from private.album_photo_albums_v3 ar where ar.team_id=t order by ar.created_at desc,ar.id desc limit 50) x;
  return out_rows;
 elsif op='create' then
  title:=btrim(args->>'title');rid:=(args->>'requestId')::uuid;
  if title is null or length(title) not between 1 and 80 or rid is null then raise exception 'Invalid album';end if;
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  select * into a from private.album_photo_albums_v3 x where x.team_id=t and x.created_by=actor and x.request_id=rid;
  if found then if a.title is distinct from title then raise exception 'Request changed';end if;
  else
   if (select count(*) from private.album_photo_albums_v3 where team_id=t)>=50 then raise exception 'Album limit';end if;
   insert into private.album_photo_albums_v3(team_id,title,created_by,request_id) values(t,title,actor,rid) returning * into a;
  end if;
  return jsonb_build_object('id',a.id,'team_id',a.team_id,'title',a.title,'created_at',a.created_at);
 end if;
 if not exists(select 1 from private.album_photo_albums_v3 x where x.team_id=t and x.id=al) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='list' then
  before_ts:=(args->>'beforeTime')::timestamptz;before_id:=(args->>'beforeId')::uuid;
  if (before_ts is null)<>(before_id is null) or (before_ts is not null and not isfinite(before_ts)) then raise exception 'Invalid cursor';end if;
  select coalesce(jsonb_agg(to_jsonb(x) order by x.created_at desc,x.id desc),'[]') into out_rows from
   (select id,team_id,album_id,'photo'::text media_type,byte_size file_size,created_at from private.album_photo_media_v3
    where team_id=t and album_id=al and state='ready' and (before_ts is null or (created_at,id)<(before_ts,before_id))
    order by created_at desc,id desc limit 6) x;
  if jsonb_array_length(out_rows)>5 then last_row:=out_rows->4;out_rows:=out_rows-5;else last_row:=null;end if;
  return jsonb_build_object('rows',out_rows,'next',case when last_row is null then null else jsonb_build_object('time',last_row->>'created_at','id',last_row->>'id') end);
 elsif op in ('capacity','reserve') then
  -- Existing notes have a separate fixed 100 MiB global ceiling; this album
  -- adds at most 100 MiB global and 25 MiB or the configured team cap.
  if op='reserve' then
   rid:=(args->>'requestId')::uuid;sz:=(args->>'size')::int;sha:=args->>'sha256';
   if rid is null or sz is null or sz not between 1 and 1048576 or sha is null or sha !~ '^[0-9a-f]{64}$' then raise exception 'Invalid photo';end if;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  select coalesce(sum(byte_size) filter(where not quota_released),0),coalesce(sum(byte_size) filter(where not quota_released and team_id=t),0)
    into g,tb from private.album_photo_media_v3;
  tb:=greatest(0,least(26214400,(select album_storage_limit_bytes from public.teams where id=t))-tb);
  g:=greatest(0,104857600-g);
  if op='capacity' then return jsonb_build_object('remaining',least(g,tb));end if;
  select * into m from private.album_photo_media_v3 x where x.team_id=t and x.album_id=al and x.uploader=actor and x.request_id=rid;
  if found then
   if m.byte_size<>sz or m.content_sha256<>sha then raise exception 'Request changed';end if;
   return jsonb_build_object('id',m.id,'state',m.state,'new',false);
  end if;
  if sz>least(g,tb) then raise exception 'Album quota exceeded' using errcode='23514';end if;
  insert into private.album_photo_media_v3(team_id,album_id,uploader,request_id,byte_size,content_sha256) values(t,al,actor,rid,sz,sha) returning * into m;
  return jsonb_build_object('id',m.id,'state',m.state,'new',true);
 elsif op='expire' then
  -- Only unclaimed reservations can release quota; claimed ones may have
  -- in-flight puts. No physical deletion of storage.objects rows.
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  with picked as (select id from private.album_photo_media_v3 where team_id=t and album_id=al and state='pending' and created_at<now()-interval '1 hour' order by created_at,id limit 100 for update skip locked)
  update private.album_photo_media_v3 m2 set state='expired',quota_released=m2.upload_started_at is null and not exists(select 1 from storage.objects o where o.bucket_id='sakura-album-photos-v3' and o.name=m2.storage_path) where m2.id in(select id from picked);
  return to_jsonb(true);
 end if;
 mid:=(args->>'id')::uuid;
 select * into m from private.album_photo_media_v3 x where x.id=mid and x.team_id=t and x.album_id=al for update;
 if not found or not private.album_photo_scope_v3(actor,sess,t,op in ('begin','finalize','upload_metadata','delete_probe','withdraw','release')) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='begin' then
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is not null or m.created_at<=now()-interval '1 hour' then return 'null'::jsonb;end if;
  update private.album_photo_media_v3 set upload_started_at=clock_timestamp() where id=mid;
  return jsonb_build_object('path',m.storage_path,'size',m.byte_size,'sha256',m.content_sha256);
 elsif op='upload_metadata' then
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is null or m.created_at<=now()-interval '1 hour' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is null or length(v) not between 1 and 256 or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'team',m.team_id,'album',m.album_id,'path',m.storage_path,'object_version',v,'byte_size',m.byte_size,'sha256',m.content_sha256);
 elsif op='finalize' then
  ver:=args->>'version';sha:=args->>'sha256';
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is null or m.created_at<=now()-interval '1 hour'
   or ver is null or length(ver) not between 1 and 256 or sha is distinct from m.content_sha256 then return 'false'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'false'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from ver or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'false'::jsonb;end if;
  update private.album_photo_media_v3 set state='ready',object_version=ver where id=mid;
  return 'true'::jsonb;
 elsif op='object' then
  if m.state<>'ready' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from m.object_version or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'team',m.team_id,'album',m.album_id,'path',m.storage_path,'object_version',v,'byte_size',m.byte_size,'sha256',m.content_sha256);
 elsif op='withdraw' then
  if m.state not in ('ready','withdrawn') then return 'null'::jsonb;end if;
  if m.state='ready' then update private.album_photo_media_v3 set state='withdrawn',withdrawn_at=clock_timestamp(),withdrawn_by=actor where id=mid;end if;
  return jsonb_build_object('id',m.id,'path',m.storage_path,'version',m.object_version,'released',m.quota_released);
 elsif op='delete_probe' then
  if m.state<>'withdrawn' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count=0 then return jsonb_build_object('id',m.id,'path',m.storage_path,'version',m.object_version,'absent',true);end if;
  if object_count<>1 or m.quota_released then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from m.object_version or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'path',m.storage_path,'version',v,'absent',false);
 elsif op='release' then
  -- For a completed immutable upload only, after trusted Storage deletion.
  -- The tombstone/unique path remains; begin and finalize can never reopen.
  if m.state<>'withdrawn' or (args->>'version') is distinct from m.object_version or exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path) then return 'false'::jsonb;end if;
  update private.album_photo_media_v3 set quota_released=true where id=mid;
  return 'true'::jsonb;
 end if;
 raise exception 'Unavailable' using errcode='42501';
end $$;
revoke all on function private.album_photo_scope_v3(uuid,uuid,uuid,boolean),private.album_photo_rate_v3(uuid,uuid,uuid,text),public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb) from public,anon,authenticated,service_role;
grant execute on function public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb) to service_role;
commit;
