-- Draft migration: validate against staging before applying.
begin;
create table public.training_categories (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id) on delete cascade,
 label text not null check (char_length(btrim(label)) between 1 and 60),
 sort_order integer not null default 0,
 active boolean not null default true,
 unique(team_id,id)
);
create unique index training_categories_label_unique on public.training_categories(team_id,lower(btrim(label)));
create table public.training_metric_definitions (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id) on delete cascade,
 label text not null check (char_length(btrim(label)) between 1 and 60),
 unit text not null check (char_length(btrim(unit)) between 1 and 20),
 sort_order integer not null default 0,
 active boolean not null default true,
 unique(team_id,id)
);
create unique index training_metric_label_unique on public.training_metric_definitions(team_id,lower(btrim(label)));
alter table public.training_categories enable row level security;
alter table public.training_metric_definitions enable row level security;
revoke all on public.training_categories,public.training_metric_definitions from public,anon,authenticated;
grant select on public.training_categories,public.training_metric_definitions to authenticated;
grant insert(team_id,label,sort_order,active) on public.training_categories to authenticated;
grant insert(team_id,label,unit,sort_order,active) on public.training_metric_definitions to authenticated;
grant update(label,sort_order,active) on public.training_categories,public.training_metric_definitions to authenticated;
-- Unit is immutable for historical comparability. No direct delete grant.
create policy category_read on public.training_categories for select to authenticated using (public.is_team_member(team_id));
create policy category_insert on public.training_categories for insert to authenticated with check (public.is_team_coach(team_id));
create policy category_update on public.training_categories for update to authenticated using (public.is_team_coach(team_id)) with check (public.is_team_coach(team_id));
create policy metric_read on public.training_metric_definitions for select to authenticated using (public.is_team_member(team_id));
create policy metric_insert on public.training_metric_definitions for insert to authenticated with check (public.is_team_coach(team_id));
create policy metric_update on public.training_metric_definitions for update to authenticated using (public.is_team_coach(team_id)) with check (public.is_team_coach(team_id));
commit;
