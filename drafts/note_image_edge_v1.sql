-- Additive candidate, requires the independently guarded team_note_images_v1.
-- The only public-facing RPCs are service_role-only, with an initially OFF gate.
begin;
create table private.note_image_edge_gate_v1(singleton boolean primary key check(singleton),enabled boolean not null default false);
insert into private.note_image_edge_gate_v1(singleton) values(true);
alter table private.note_image_edge_gate_v1 enable row level security;
revoke all on private.note_image_edge_gate_v1 from public,anon,authenticated,service_role;
grant select on private.note_image_edge_gate_v1 to service_role;
create table private.note_image_edge_month_v1(
 month_start date primary key, requests integer not null default 0 check(requests>=0),
 uploads integer not null default 0 check(uploads>=0), downloads integer not null default 0 check(downloads>=0));
create table private.note_image_edge_actor_day_v1(
 actor uuid not null, day date not null, requests integer not null default 0 check(requests>=0),
 uploads integer not null default 0 check(uploads>=0), downloads integer not null default 0 check(downloads>=0),
 primary key(actor,day));
alter table private.note_image_edge_month_v1 enable row level security;
alter table private.note_image_edge_actor_day_v1 enable row level security;
revoke all on private.note_image_edge_month_v1,private.note_image_edge_actor_day_v1 from public,anon,authenticated,service_role;
grant select,insert,update on private.note_image_edge_month_v1,private.note_image_edge_actor_day_v1 to service_role;
-- Rate is shared across Edge instances and charged before any image work.
-- Counts are intentionally conservative (including failed requests); user IDs
-- never leave the server. No storage cleanup or data erasure here.
create function public.note_image_edge_rate_v1(p_actor uuid,p_action text) returns boolean
language plpgsql security invoker set search_path='' as $$
declare d date:=(now() at time zone 'UTC')::date; m date:=date_trunc('month',now() at time zone 'UTC')::date;
 a private.note_image_edge_actor_day_v1%rowtype; g private.note_image_edge_month_v1%rowtype;
 up integer:=case when p_action='upload' then 1 else 0 end;
 down integer:=case when p_action='download' then 1 else 0 end;
begin
 if current_user<>'service_role' or p_actor is null or p_action is null or p_action not in ('ready','list','capacity','upload','withdraw','download') then return false;end if;
 if not coalesce((select enabled from private.note_image_edge_gate_v1 where singleton),false) then return false;end if;
 if not exists(select 1 from public.team_members where user_id=p_actor and role in ('coach','athlete','parent')) then return false;end if;
 perform pg_catalog.pg_advisory_xact_lock(741852,3);
 insert into private.note_image_edge_month_v1(month_start) values(m) on conflict do nothing;
 select * into g from private.note_image_edge_month_v1 where month_start=m for update;
 if g.requests>=5000 or g.uploads+up>100 or g.downloads+down>500 then return false;end if;
 insert into private.note_image_edge_actor_day_v1(actor,day) values(p_actor,d) on conflict do nothing;
 select * into a from private.note_image_edge_actor_day_v1 where actor=p_actor and day=d for update;
 if a.requests>=120 or a.uploads+up>10 or a.downloads+down>60 then return false;end if;
 update private.note_image_edge_month_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where month_start=m;
 update private.note_image_edge_actor_day_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where actor=p_actor and day=d;
 return true;
end $$;
revoke all on function public.note_image_edge_rate_v1(uuid,text) from public,anon,authenticated;
grant execute on function public.note_image_edge_rate_v1(uuid,text) to service_role;
-- Fixed shapes map the existing server adapter's private statements. This
-- entry is never granted to the browser, never executes dynamic SQL, and
-- refuses all operations including private object metadata when OFF.
create function public.note_image_edge_dispatch_v1(p_op text,p_args jsonb) returns jsonb
language plpgsql security invoker set search_path='' as $$
declare expected integer; result jsonb; extra bigint;
begin
 if current_user<>'service_role' or not coalesce((select enabled from private.note_image_edge_gate_v1 where singleton),false) then raise exception 'Image service unavailable' using errcode='42501';end if;
 expected:=case p_op when 'session' then 2 when 'reserve' then 5 when 'begin' then 2 when 'finalize' then 4 when 'withdraw' then 5 when 'capacity' then 3 when 'object' then 3 when 'metadata' then 1 else null end;
 if expected is null or p_args is null or jsonb_typeof(p_args)<>'array' or jsonb_array_length(p_args)<>expected or octet_length(p_args::text)>2048 then raise exception 'Invalid operation' using errcode='22023';end if;
 case p_op
 when 'session' then result:=jsonb_build_array(jsonb_build_object('result',private.note_image_session_active_v1((p_args->>0)::uuid,(p_args->>1)::uuid)));
 when 'reserve' then
  -- Retain headroom for other buckets and stop on unknown object sizes.
  if exists(select 1 from storage.objects where bucket_id<>'sakura-note-images-v1' and coalesce(metadata->>'size','') !~ '^[0-9]{1,12}$') then raise exception 'Storage capacity unknown' using errcode='23514';end if;
  select coalesce(sum((metadata->>'size')::bigint),0) into extra from storage.objects where bucket_id<>'sakura-note-images-v1';
  if extra>104857600 then raise exception 'Storage capacity exceeded' using errcode='23514';end if;
  result:=jsonb_build_array(jsonb_build_object('result',private.reserve_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid,(p_args->>3)::integer,(p_args->>4)::integer)));
 when 'begin' then result:=jsonb_build_array(jsonb_build_object('result',private.begin_note_image_upload_v1((p_args->>0)::uuid,(p_args->>1)::uuid)));
 when 'finalize' then result:=jsonb_build_array(jsonb_build_object('result',private.finalize_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,p_args->>2,p_args->>3)));
 when 'withdraw' then result:=jsonb_build_array(jsonb_build_object('result',private.withdraw_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid,(p_args->>3)::integer,(p_args->>4)::uuid)));
 when 'capacity' then result:=jsonb_build_array(jsonb_build_object('result',private.note_image_capacity_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid)));
 when 'object' then select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) into result from private.note_image_object_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid) r;
 when 'metadata' then select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) into result from private.note_image_storage_metadata_v1(p_args->>0) r;
 end case;
 return result;
end $$;
revoke all on function public.note_image_edge_dispatch_v1(text,jsonb) from public,anon,authenticated;
grant execute on function public.note_image_edge_dispatch_v1(text,jsonb) to service_role;
commit;
