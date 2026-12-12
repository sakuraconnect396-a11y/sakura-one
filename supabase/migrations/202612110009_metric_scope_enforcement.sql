begin;
create function public.validate_training_metric_event_scope()
returns trigger language plpgsql security invoker set search_path=''
as $$
begin
 if not exists(
  select 1 from public.training_metric_definitions m
  join public.athletes a on a.team_id=m.team_id
  where m.team_id=new.team_id and m.id=new.metric_id and a.id=new.athlete_id
  and m.active and (cardinality(m.event_scope)=0 or btrim(coalesce(a.event,''))=any(m.event_scope))
 ) then raise exception 'Metric is not available for this athlete event'; end if;
 return new;
end;
$$;
revoke all on function public.validate_training_metric_event_scope() from public,anon,authenticated;
create trigger validate_training_metric_event_scope before insert on public.training_metric_values
for each row execute function public.validate_training_metric_event_scope();
-- Existing historical values can still be corrected after a scope change.
commit;
