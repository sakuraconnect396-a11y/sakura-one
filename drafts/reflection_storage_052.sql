-- Draft only: do not deploy before integration and isolated tests.
begin;
create table public.reflection_templates_052 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id),
 period text not null check(period in ('monthly','annual','competition','camp')),
 version integer not null check(version>0),
 enabled boolean not null default false,
 submission_mode text not null default 'submission' check(submission_mode in ('submission','memo')),
 fields jsonb not null default '[{"id":"reflection","label":"振り返り","type":"text","mode":"optional"}]'::jsonb check(jsonb_typeof(fields)='array'),
 created_at timestamptz not null default now(),
 unique(team_id,period,version),unique(team_id,id)
);
create table public.reflection_records_052 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 template_id uuid not null,
 target_key text not null check(length(btrim(target_key)) between 1 and 200),
 status text not null default 'draft' check(status in ('draft','submitted','memo')),
 answers jsonb not null default '{}'::jsonb check(jsonb_typeof(answers)='object'),
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(),
 submitted_at timestamptz,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 foreign key(team_id,template_id) references public.reflection_templates_052(team_id,id),
 unique(team_id,id),
 check((status='submitted')=(submitted_at is not null))
);
create index reflection_records_052_athlete on public.reflection_records_052(team_id,athlete_id,submitted_at);
alter table public.reflection_templates_052 enable row level security;
alter table public.reflection_records_052 enable row level security;
revoke all on public.reflection_templates_052,public.reflection_records_052 from public,anon,authenticated;
-- No client grants yet. Add validated write RPCs and role policies in a later draft.
-- Deliberately fail closed until assignment, template validation and sharing are implemented.
commit;
