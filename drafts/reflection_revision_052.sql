begin;
alter table public.reflection_records_052 add column revision bigint not null default 1 check(revision>0);
alter table public.reflection_records_052 add column period text;
update public.reflection_records_052 r set period=t.period from public.reflection_templates_052 t where t.id=r.template_id and t.team_id=r.team_id;
alter table public.reflection_records_052 alter column period set not null;
alter table public.reflection_templates_052 add unique(team_id,id,period);
alter table public.reflection_records_052 add foreign key(team_id,template_id,period) references public.reflection_templates_052(team_id,id,period);
alter table public.reflection_records_052 add unique(team_id,athlete_id,period,target_key);
-- A target key must be canonicalized by the future write endpoint.
-- Revision compare-and-swap must be enforced by the write endpoint; no client writes granted here.
commit;
