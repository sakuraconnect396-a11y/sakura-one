-- Draft: apply after 202612110001 and validate on staging.
begin;
alter table public.training_logs add constraint training_logs_metric_identity unique(team_id,athlete_id,id);
create table public.training_metric_values (
 team_id uuid not null,
 athlete_id uuid not null,
 log_id uuid not null,
 metric_id uuid not null,
 value numeric(14,3) not null check(value >= 0),
 primary key(team_id,log_id,metric_id),
 foreign key(team_id,athlete_id,log_id) references public.training_logs(team_id,athlete_id,id) on delete cascade,
 foreign key(team_id,metric_id) references public.training_metric_definitions(team_id,id)
);
alter table public.training_metric_values enable row level security;
revoke all on public.training_metric_values from public,anon,authenticated;
grant select on public.training_metric_values to authenticated;
grant insert(team_id,athlete_id,log_id,metric_id,value) on public.training_metric_values to authenticated;
grant update(value) on public.training_metric_values to authenticated;
grant delete on public.training_metric_values to authenticated;
create policy metric_value_read on public.training_metric_values for select to authenticated using (
 exists(select 1 from public.training_logs l where l.team_id=training_metric_values.team_id and l.athlete_id=training_metric_values.athlete_id and l.id=training_metric_values.log_id)
);
create policy metric_value_insert on public.training_metric_values for insert to authenticated with check (
 public.is_team_member(team_id) and
 (public.is_team_coach(team_id) or exists(select 1 from public.athletes a where a.team_id=training_metric_values.team_id and a.id=training_metric_values.athlete_id and a.user_id=auth.uid() and a.status='active'))
 and exists(select 1 from public.training_metric_definitions m where m.team_id=training_metric_values.team_id and m.id=training_metric_values.metric_id and m.active)
);
create policy metric_value_update on public.training_metric_values for update to authenticated using (
 public.is_team_member(team_id) and
 (public.is_team_coach(team_id) or exists(select 1 from public.athletes a where a.team_id=training_metric_values.team_id and a.id=training_metric_values.athlete_id and a.user_id=auth.uid() and a.status='active'))
);
create policy metric_value_delete on public.training_metric_values for delete to authenticated using (
 public.is_team_member(team_id) and
 (public.is_team_coach(team_id) or exists(select 1 from public.athletes a where a.team_id=training_metric_values.team_id and a.id=training_metric_values.athlete_id and a.user_id=auth.uid() and a.status='active'))
);
create index training_metric_values_athlete_idx on public.training_metric_values(team_id,athlete_id,metric_id);
commit;
