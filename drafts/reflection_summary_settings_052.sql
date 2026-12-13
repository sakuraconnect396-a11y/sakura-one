-- Draft only. Apply after reflection_storage_052.sql in isolated testing.
begin;
alter table public.reflection_templates_052
 add column summary_metrics text[] not null default '{}'::text[],
 add constraint reflection_summary_metrics_allowed_052 check (
  array_position(summary_metrics,null) is null
  and summary_metrics <@ array['sessionCount','trainingDays','distanceMeters','durationMinutes','competitionResults','personalBestCount']::text[]
  and cardinality(summary_metrics)<=6
  and coalesce(array_ndims(summary_metrics),1)=1
 );
-- Existing template RLS remains in force. No new client grants.
-- Future coach settings endpoint must insert a new version, never mutate history.
commit;
