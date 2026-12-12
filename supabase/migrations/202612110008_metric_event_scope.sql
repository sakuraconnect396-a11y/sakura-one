begin;
alter table public.training_metric_definitions add column event_scope text[] not null default '{}';
alter table public.training_metric_definitions add constraint metric_event_scope_limit check(cardinality(event_scope)<=100 and array_position(event_scope,null) is null);
grant update(event_scope) on public.training_metric_definitions to authenticated;
-- Empty scope means all events. Existing definitions and recorded values are retained.
-- UI must filter new entries by athlete event; historical entries remain readable.
commit;
