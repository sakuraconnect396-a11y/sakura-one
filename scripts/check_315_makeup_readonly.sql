-- Read-only on each source. No team, athlete, or event identifiers leave the DB.
select not exists(select from public.event_attendance a where a.related_event_id is not null and not exists(select from public.team_events e where e.id=a.related_event_id and e.team_id=a.team_id)) as attendance_links_ok;
-- Beta only. The production schema has no makeup_requests relation.
select not exists(select from public.makeup_requests where status='pending') as pending_clear,
not exists(select from public.makeup_requests m
 left join public.athletes a on (a.team_id,a.id)=(m.team_id,m.athlete_id)
 left join public.team_events s on (s.team_id,s.id)=(m.team_id,m.source_event_id)
 left join public.team_events t on (t.team_id,t.id)=(m.team_id,m.target_event_id)
 where a.id is null or s.id is null or t.id is null or s.id=t.id) as reference_ok,
 not exists(select from public.makeup_requests where status in ('pending','approved') group by team_id,athlete_id,target_event_id having count(*)>1) as no_target_collision;
