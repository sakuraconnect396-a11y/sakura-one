-- Synthetic pre-existing data for testing backup, restore and additive migration.
insert into public.teams(id) values ('71000000-0000-0000-0000-000000000001');
insert into public.athletes(id,team_id,status,name)
values ('72000000-0000-0000-0000-000000000001','71000000-0000-0000-0000-000000000001','active','Synthetic Existing Athlete');
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,times,distance_km)
values ('73000000-0000-0000-0000-000000000001','71000000-0000-0000-0000-000000000001',
        '72000000-0000-0000-0000-000000000001','2026-11-30','既存の架空日誌','3:41',4.25);
