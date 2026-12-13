-- Runs after ranking_fixture.sql and the historical ranking candidate.
INSERT INTO public.teams(id) VALUES
    ('61000000-0000-0000-0000-000000000001'),
    ('61000000-0000-0000-0000-000000000002');
INSERT INTO public.team_members VALUES
    ('61000000-0000-0000-0000-000000000001','62000000-0000-0000-0000-000000000001','parent'),
    ('61000000-0000-0000-0000-000000000002','62000000-0000-0000-0000-000000000002','coach'),
    ('61000000-0000-0000-0000-000000000001','62000000-0000-0000-0000-000000000003','coach'),
    ('61000000-0000-0000-0000-000000000001','62000000-0000-0000-0000-000000000004','athlete');
INSERT INTO public.athletes(team_id,id,user_id,status,name,grade) VALUES
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000001',NULL,'active','Fixture Active',''),
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000002',NULL,'withdrawn','Fixture Withdrawn','');
INSERT INTO public.competition_records(team_id, athlete_id, event, result_value, result_unit, competition_date, approval_status, official)
VALUES
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000001','100m',12,'seconds','2026-12-01','approved',true),
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000001','100m',13,'seconds','2026-12-02','approved',true),
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000001','100m',10,'seconds','2026-12-03','pending',true),
    ('61000000-0000-0000-0000-000000000001','63000000-0000-0000-0000-000000000002','100m',11,'seconds','2026-12-01','approved',true);

SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','62000000-0000-0000-0000-000000000003',false);
DO $test$
DECLARE team uuid := '61000000-0000-0000-0000-000000000001';
BEGIN
    IF (SELECT count(*) FROM public.get_team_rankings(team,true)) <> 0
       OR (SELECT count(*) FROM public.get_team_rankings(team,NULL)) <> 0
       OR NOT EXISTS (SELECT 1 FROM public.get_team_rankings(team,false)
           WHERE athlete_name = 'Fixture Active' AND result_value = 12 AND ranking = 1)
       OR (SELECT count(*) FROM public.get_team_rankings(team,false)) <> 1 THEN
        RAISE EXCEPTION 'historical privacy or active ranking regression';
    END IF;
END;
$test$;
DO $test$
DECLARE who uuid; historic boolean;
BEGIN
  FOREACH who IN ARRAY ARRAY['62000000-0000-0000-0000-000000000001'::uuid,
        '62000000-0000-0000-0000-000000000002'::uuid,'62000000-0000-0000-0000-000000000004'::uuid] LOOP
    PERFORM set_config('request.jwt.claim.sub',who::text,false);
    FOREACH historic IN ARRAY ARRAY[false,true] LOOP
      BEGIN
        PERFORM public.get_team_rankings('61000000-0000-0000-0000-000000000001',historic);
        RAISE EXCEPTION 'non-coach or cross-team ranking unexpectedly allowed';
      EXCEPTION WHEN insufficient_privilege THEN NULL;
      END;
    END LOOP;
  END LOOP;
END;
$test$;
RESET ROLE;
DELETE FROM public.team_members
 WHERE team_id='61000000-0000-0000-0000-000000000001'
 AND user_id='62000000-0000-0000-0000-000000000003' AND role='coach';
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','62000000-0000-0000-0000-000000000003',false);
DO $test$
BEGIN
    PERFORM public.get_team_rankings('61000000-0000-0000-0000-000000000001',false);
    RAISE EXCEPTION 'revoked coach retained ranking access';
EXCEPTION WHEN insufficient_privilege THEN NULL;
END;
$test$;
RESET ROLE;
SET ROLE anon;
DO $test$
BEGIN
    IF has_function_privilege(current_user,'public.get_team_rankings(uuid,boolean)','EXECUTE') THEN
        RAISE EXCEPTION 'anonymous ranking unexpectedly granted';
    END IF;
END;
$test$;
RESET ROLE;
