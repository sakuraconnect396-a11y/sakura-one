-- 315 review guard fingerprints, 2026-12-31. Known = any review stage.
-- No function bodies returned. Matching alone never authorizes a migration.
with expected(sig, fingerprint) as (values
  ('public.practice_roster_v1()','ea05f7c49b2b9f54230a2c2d5f3646cf'),
  ('public.notify_team_event()','9df99dde9df988e4cafc2f9840e7f870'),
  ('public.register_event_athletes(uuid,uuid,uuid[])','7002b840fcb44de0a486a60b5da597e6'),
  ('private.prevent_duplicate_team_event_037()','f51c15c6bc2d4d3fccfabb8fc33d3035'),
  ('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)','c20da31b9524b8bfbe6efc23ae03a610'),
  ('sakura_private.decide_makeup(uuid,uuid,boolean)','41bdd76f3299cb9a5dd83ea77c3c7363'),
  ('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)','4d9061ddfb30f76352a903447647bc45'),
  ('sakura_private.decide_makeup(uuid,uuid,boolean)','b22ebdf40dd0db80aee9f4c299940893'),
  ('sakura_private.check_makeup_events(uuid,uuid,uuid,uuid)','6d259025f343427fe0534e682265121b'),
  ('sakura_private.off_day_roster_111(uuid,uuid,uuid)','059ac38da4204809c327c9b6d6e519c6'),
  ('sakura_private.check_practice_class_v1()','938c65a41868a885e9f06930a8fbd588'),
  ('public.notify_training_menu()','807b6c7bb47e33fdfd7d29f8c221888a'),
  ('private.log_attendance_history_v1()','826f5f6ec42153755628ac707e91c5ff'),
  ('public.notify_attendance_change()','ec1cccba902c69803eddccfaa40a3b5d'),
  ('public.update_attendance_time()','b61fd694235d4b46350f2a13281cc47b')
)
select sig, case when count(p.oid)=0 then 'missing' when bool_or(md5(p.prosrc)=fingerprint) then 'known' else 'different' end as state
from expected left join pg_catalog.pg_proc p on p.oid=pg_catalog.to_regprocedure(sig)
group by sig order by sig;
