-- REVIEW ONLY. Isolated fixture first; do not apply to a live project.
-- Own private tables; never reuse team_events or athlete_schedule_entries.
begin;
set local lock_timeout='5s';
create schema if not exists private;
create table private.coach_lesson_bookings_v1 (
 id uuid primary key, team_id uuid not null references public.teams(id) on delete cascade,
 athlete_id uuid not null, coach_id uuid not null,
 options jsonb not null check(jsonb_typeof(options)='array' and jsonb_array_length(options) =1),
 location text not null check(length(location)<=160), detail text not null check(length(detail)<=500),
 state text not null check(state in ('confirmed','cancelled')),
 choice integer, starts_at timestamptz, ends_at timestamptz,
 created_action text not null check(created_action in ('create_confirmed')),
 revision integer not null default 1 check(revision>0),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 check(choice is null or choice between 1 and jsonb_array_length(options)),
    check((state='confirmed' and choice is not null and starts_at is not null and ends_at is not null and starts_at<ends_at)
    or(state='cancelled' and starts_at is null and ends_at is null))
);
alter table private.coach_lesson_bookings_v1 enable row level security;
revoke all on private.coach_lesson_bookings_v1 from public,anon,authenticated;
create index coach_lesson_bookings_v1_team_target on private.coach_lesson_bookings_v1(team_id,athlete_id,created_at);
create index coach_lesson_bookings_v1_coach_confirmed on private.coach_lesson_bookings_v1(coach_id,starts_at,ends_at) where state='confirmed';
create index coach_lesson_bookings_v1_athlete_confirmed on private.coach_lesson_bookings_v1(athlete_id,starts_at,ends_at) where state='confirmed';

create function private.coach_lesson_actor_v1() returns uuid
language plpgsql stable security definer set search_path='' as $$
declare actor uuid:=auth.uid();sid uuid;
begin
 begin sid:=(auth.jwt()->>'session_id')::uuid;exception when invalid_text_representation then sid:=null;end;
 if actor is null or sid is null or coalesce(auth.jwt()->>'is_anonymous','false')='true' or not exists(select 1 from auth.sessions s where s.id=sid and s.user_id=actor and (s.not_after is null or s.not_after>now())) then
  return null;
 end if;
 return actor;
end $$;

-- Current memberships and link only; never rely on old UI or a cached role claim.
-- The creating coach manages the booking. Other coaches cannot see it.
create function private.coach_lesson_scope_v1(t uuid,a uuid,c uuid,u uuid) returns text
language sql stable security definer set search_path='' as $$
 select case
 when u is null or not exists(select 1 from public.athletes x where x.team_id=t and x.id=a)
 or not exists(select 1 from public.team_members m where m.team_id=t and m.user_id=c and m.role='coach') then null
 when u=c then 'coach'
 else null end
$$;
-- Explicit, bounded, canonical timestamps. Japan display uses Asia/Tokyo;
-- offsets are mandatory so cross-device timezone differences cannot change slots.
create function private.coach_lesson_options_v1(p jsonb) returns jsonb
language plpgsql volatile set search_path='' as $$
declare x jsonb;s timestamptz;e timestamptz;outv jsonb:='[]'::jsonb;
begin
 if p is null or jsonb_typeof(p)<>'array' or jsonb_array_length(p) <>1 then raise exception '日時は1件です' using errcode='22023';end if;
 for x in select y.value from jsonb_array_elements(p) y loop
  if jsonb_typeof(x)<>'object' or coalesce(x->>'start','') !~ '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?(Z|[+-]\d{2}:\d{2})$'
   or coalesce(x->>'end','') !~ '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?(Z|[+-]\d{2}:\d{2})$' then raise exception '日時の形式を確認してください' using errcode='22023';end if;
  s:=(x->>'start')::timestamptz;e:=(x->>'end')::timestamptz;
  if not isfinite(s) or not isfinite(e) or e<=s or e-s>interval '12 hours' or s<=clock_timestamp() or s>now()+interval '2 years'
   or (s at time zone 'Asia/Tokyo')::date<>(e at time zone 'Asia/Tokyo')::date then raise exception '同じ日の開始・終了日時を確認してください' using errcode='22023';end if;
  if exists(select 1 from jsonb_array_elements(outv) y where (y.value->>'start')::timestamptz=s and (y.value->>'end')::timestamptz=e) then raise exception '候補日時が重複しています' using errcode='22023';end if;
  outv:=outv||jsonb_build_array(jsonb_build_object('start',s,'end',e));
 end loop;
 return outv;
end $$;

create function private.coach_lesson_public_row_v1(r private.coach_lesson_bookings_v1,u uuid) returns jsonb
language sql stable security definer set search_path='' as $$
 select jsonb_build_object('id',r.id,'team_id',r.team_id,'athlete_id',r.athlete_id,'athlete_name',x.name,
 'role',private.coach_lesson_scope_v1(r.team_id,r.athlete_id,r.coach_id,u),'options',r.options,
 'location',r.location,'detail',r.detail,'state',r.state,'choice',r.choice,'starts_at',r.starts_at,'ends_at',r.ends_at,'revision',r.revision)
 from public.athletes x where x.team_id=r.team_id and x.id=r.athlete_id
 and private.coach_lesson_scope_v1(r.team_id,r.athlete_id,r.coach_id,u) is not null
$$;

create function public.coach_lesson_bookings_read_v1(p_team uuid,p_athlete uuid,p_from timestamptz,p_to timestamptz) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare u uuid:=private.coach_lesson_actor_v1();v jsonb;n int;
begin
 if u is null or not exists(select 1 from public.team_members m where m.team_id=p_team and m.user_id=u and m.role='coach') then raise exception '閲覧できません' using errcode='42501';end if;
 if p_from is null or p_to is null or not isfinite(p_from) or not isfinite(p_to) or p_to<=p_from or p_to-p_from>interval '367 days' then raise exception '表示期間を確認してください' using errcode='22023';end if;
 select count(*),coalesce(jsonb_agg(q.payload order by q.created_at,q.id),'[]'::jsonb) into n,v from (
  select r.created_at,r.id,private.coach_lesson_public_row_v1(r,u) payload
  from private.coach_lesson_bookings_v1 r
  where r.team_id=p_team and (p_athlete is null or r.athlete_id=p_athlete)
   and private.coach_lesson_scope_v1(r.team_id,r.athlete_id,r.coach_id,u) is not null
   and r.coach_id=u and (r.options->0->>'start')::timestamptz>=p_from and (r.options->0->>'start')::timestamptz<p_to
  order by r.created_at,r.id limit 501
 ) q;
 if n>500 then raise exception '対象が多すぎます。期間を短くしてください' using errcode='22023';end if;
 return v;
end $$;

-- Exact read-back of an uncertain write; no resending by the client.
create function public.coach_lesson_booking_read_one_v1(p_team uuid,p_id uuid) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare u uuid:=private.coach_lesson_actor_v1();v jsonb;
begin
 if u is null or not exists(select 1 from public.team_members m where m.team_id=p_team and m.user_id=u and m.role='coach') then raise exception '閲覧できません' using errcode='42501';end if;
 select private.coach_lesson_public_row_v1(r,u) into v from private.coach_lesson_bookings_v1 r where r.team_id=p_team and r.id=p_id and r.coach_id=u;
 return v;
end $$;

-- All mutations use one transaction mutex. This serializes confirm of
-- overlapping slots across teams for the same coach and the same athlete.
-- Direct API writes are denied. A stale revision cannot replace an answer.
create function public.coach_lesson_booking_write_v1(p_team uuid,p_id uuid,p_action text,p_revision integer default null,
 p_athlete uuid default null,p_options jsonb default null,p_location text default null,p_detail text default null,p_choice integer default null)
 returns jsonb language plpgsql security definer set search_path='' set lock_timeout='5s' as $$
declare u uuid:=private.coach_lesson_actor_v1();r private.coach_lesson_bookings_v1%rowtype;
 opts jsonb;st timestamptz;en timestamptz;idx integer;next_state text;
begin
 if u is null or p_team is null or p_id is null then raise exception '操作できません' using errcode='42501';end if;
 if p_action not in ('create_confirmed','replace_confirmed','cancel') or p_action is null then raise exception '操作を確認してください' using errcode='22023';end if;
 -- Require read committed for a fresh snapshot following the global lock.
 if current_setting('transaction_isolation')<>'read committed' then raise exception '再読み込みしてください' using errcode='40001';end if;
 perform pg_advisory_xact_lock(110249,1);
 -- Prevent session revocation and actor membership change during mutation.
 perform 1 from auth.sessions s where s.id=(auth.jwt()->>'session_id')::uuid and s.user_id=u and (s.not_after is null or s.not_after>now()) for share;
 if not found then raise exception '操作できません' using errcode='42501';end if;
  perform 1 from public.team_members m where m.team_id=p_team and m.user_id=u and m.role='coach' for share;
  if not found then raise exception '登録できません' using errcode='42501';end if;
 select * into r from private.coach_lesson_bookings_v1 where id=p_id and team_id=p_team and coach_id=u for update;
 if p_action ='create_confirmed' then
  perform 1 from public.athletes x where x.team_id=p_team and x.id=p_athlete and x.status='active' for share;
  if not found then raise exception '登録できません' using errcode='42501';end if;
  opts:=private.coach_lesson_options_v1(p_options);
  if length(coalesce(p_location,''))>160 or length(coalesce(p_detail,''))>500 then raise exception '場所・内容が長すぎます' using errcode='22023';end if;
  if r.id is not null then
   if r.coach_id=u and r.athlete_id=p_athlete and r.options=opts and r.location=coalesce(p_location,'') and r.detail=coalesce(p_detail,'') and r.created_action=p_action then
    return private.coach_lesson_public_row_v1(r,u);
   end if;
   raise exception '登録内容を再確認してください' using errcode='40001';
  end if;
  r.id:=p_id;r.team_id:=p_team;r.athlete_id:=p_athlete;r.coach_id:=u;r.options:=opts;
  r.location:=coalesce(p_location,'');r.detail:=coalesce(p_detail,'');r.revision:=1;
  next_state:='confirmed';idx:=1;
 else
  if r.id is null then raise exception '操作できません' using errcode='42501';end if;
  perform 1 from public.athletes x where x.team_id=p_team and x.id=r.athlete_id and (x.status='active' or p_action='cancel') for share;
  if not found then raise exception '操作できません' using errcode='42501';end if;
  if r.revision is distinct from p_revision or r.state='cancelled' then raise exception '予定が更新されています。再読み込みしてください' using errcode='40001';end if;
  opts:=r.options;idx:=r.choice;
  if p_action='replace_confirmed' then
   perform 1 from public.athletes x where x.team_id=p_team and x.id=p_athlete and x.status='active' for share;
   if not found then raise exception '対象選手を確認してください' using errcode='42501';end if;
   r.athlete_id:=p_athlete;
   opts:=private.coach_lesson_options_v1(p_options);
   if length(coalesce(p_location,''))>160 or length(coalesce(p_detail,''))>500 then raise exception '場所・内容が長すぎます' using errcode='22023';end if;
   r.location:=coalesce(p_location,'');r.detail:=coalesce(p_detail,'');
   idx:=1;next_state:='confirmed';
  else next_state:='cancelled';end if;
 end if;
 if next_state='confirmed' then
  st:=(opts->(idx-1)->>'start')::timestamptz;en:=(opts->(idx-1)->>'end')::timestamptz;
  if st<=clock_timestamp() then raise exception '過去の日時は選択できません' using errcode='22023';end if;
  if next_state='confirmed' and exists(select 1 from private.coach_lesson_bookings_v1 q
   where q.id<>p_id and q.state='confirmed' and (q.coach_id=r.coach_id or q.athlete_id=r.athlete_id)
    and q.starts_at<en and q.ends_at>st) then raise exception '同じ時間帯に個人レッスンがあります。別の日時を選んでください' using errcode='23P01';end if;
 end if;
 if next_state<>'confirmed' then st:=null;en:=null;end if;
 if p_action ='create_confirmed' then
  insert into private.coach_lesson_bookings_v1(id,team_id,athlete_id,coach_id,options,location,detail,state,choice,starts_at,ends_at,created_action)
  values(r.id,r.team_id,r.athlete_id,r.coach_id,opts,r.location,r.detail,next_state,idx,st,en,p_action) returning * into r;
 else
  update private.coach_lesson_bookings_v1 set athlete_id=r.athlete_id,options=opts,location=r.location,detail=r.detail,state=next_state,choice=idx,starts_at=st,ends_at=en,revision=r.revision+1,updated_at=now()
   where id=p_id and team_id=p_team returning * into r;
 end if;
 return private.coach_lesson_public_row_v1(r,u);
end $$;

revoke all on function private.coach_lesson_actor_v1(),private.coach_lesson_scope_v1(uuid,uuid,uuid,uuid),private.coach_lesson_options_v1(jsonb),private.coach_lesson_public_row_v1(private.coach_lesson_bookings_v1,uuid) from public,anon,authenticated;
revoke all on function public.coach_lesson_bookings_read_v1(uuid,uuid,timestamptz,timestamptz),public.coach_lesson_booking_read_one_v1(uuid,uuid),public.coach_lesson_booking_write_v1(uuid,uuid,text,integer,uuid,jsonb,text,text,integer) from public,anon,authenticated;
grant execute on function public.coach_lesson_bookings_read_v1(uuid,uuid,timestamptz,timestamptz),public.coach_lesson_booking_read_one_v1(uuid,uuid),public.coach_lesson_booking_write_v1(uuid,uuid,text,integer,uuid,jsonb,text,text,integer) to authenticated;
commit;
