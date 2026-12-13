-- Only synthetic identities and records; run in the disposable recovery catalog.
begin;
insert into private.reflection_assignment_managers_052(team_id,user_id)
values('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001');
select set_config('test.recovery_team','00000000-0000-0000-0000-000000000001',true);
select set_config('test.recovery_athlete','20000000-0000-0000-0000-000000000001',true);
select set_config('test.recovery_fields','[{"id":"reflection","label":"振り返り","type":"text","mode":"required"}]',true);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
select public.reflection_settings_save_052(current_setting('test.recovery_team')::uuid,'monthly',true,current_setting('test.recovery_fields')::jsonb,array['trainingDays'],true,0,'submission');
select public.reflection_settings_save_052(current_setting('test.recovery_team')::uuid,'annual',true,current_setting('test.recovery_fields')::jsonb,array[]::text[],false,0,'memo');
select public.reflection_assignment_save_052(current_setting('test.recovery_team')::uuid,current_setting('test.recovery_athlete')::uuid,auth.uid(),true);
select public.reflection_deadline_save_052(current_setting('test.recovery_team')::uuid,'monthly','2026-11','2026-11-30',true);
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
select public.reflection_save_052(current_setting('test.recovery_team')::uuid,current_setting('test.recovery_athlete')::uuid,'monthly','2026-12','{"reflection":"Synthetic submission"}',true,null);
select public.reflection_save_052(current_setting('test.recovery_team')::uuid,current_setting('test.recovery_athlete')::uuid,'monthly','2026-11','{"reflection":"Synthetic draft"}',false,null);
select public.reflection_save_052(current_setting('test.recovery_team')::uuid,current_setting('test.recovery_athlete')::uuid,'annual','2026','{"reflection":"Synthetic memo"}',false,null);
select public.reflection_privacy_save_052(current_setting('test.recovery_team')::uuid,current_setting('test.recovery_athlete')::uuid,true,false,false,false);
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
select public.reflection_add_feedback_052(current_setting('test.recovery_team')::uuid,id,'Synthetic coach comment')
from public.reflection_records_052 where period='monthly' and target_key='2026-12';
reset role;
do $$begin
 if private.generate_reflection_reminders_052('2026-12-01')<>1 then
  raise exception 'Expected exactly one synthetic reminder before backup';
 end if;
end$$;
commit;
