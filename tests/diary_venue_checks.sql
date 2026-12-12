-- Execute after correction and historical ranking checks on combined fixture.
-- No real member data.
insert into public.team_locations(id,team_id,name,is_active) values
('51000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','Fixture East',true),
('51000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','Fixture West',true),
('51000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001','Inactive',false),
('51000000-0000-0000-0000-000000000004','00000000-0000-0000-0000-000000000002','Other team',true);
set role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000002',false);
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; a uuid:='20000000-0000-0000-0000-000000000001'; l uuid:='41000000-0000-0000-0000-000000000001'; e uuid:='51000000-0000-0000-0000-000000000001'; w uuid:='51000000-0000-0000-0000-000000000002'; bad uuid; s jsonb:='{"distance_km":6.25,"condition":8}';
begin
 if public.create_training_diary_with_venue(l,t,a,'2026-12-11','Venue test','{}',s,e)<>l then raise exception 'create failed'; end if;
 if public.create_training_diary_with_venue(l,t,a,'2026-12-11','Venue test','{}',s,e)<>l then raise exception 'retry failed'; end if;
 if (select count(*) from public.training_logs where id=l and distance_km=6.25 and location_id=e)<>1 then raise exception 'canonical save failed'; end if;
 begin
 perform public.create_training_diary_with_venue(l,t,a,'2026-12-11','Venue test','{}',s,w);
 raise exception 'changed retry succeeded' using errcode='XX000';
 exception when raise_exception then null;
 end;
 foreach bad in array array['51000000-0000-0000-0000-000000000003'::uuid,'51000000-0000-0000-0000-000000000004'::uuid] loop
 begin
 perform public.edit_training_diary_with_venue(t,a,l,'2026-12-11','Bad edit','{}','{"distance_km":99}',bad);
 raise exception 'invalid venue accepted' using errcode='XX000';
 exception when raise_exception or foreign_key_violation then null;
 end;
 end loop;
 if not exists(select 1 from public.training_logs where id=l and distance_km=6.25 and location_id=e and detail='Venue test') then raise exception 'invalid edit was not rolled back'; end if;
 perform public.edit_training_diary_with_venue(t,a,l,'2026-12-11','Venue edited','{}','{"distance_km":7.5}',w);
 if not exists(select 1 from public.training_logs where id=l and distance_km=7.5 and location_id=w and condition=8) then raise exception 'venue edit failed'; end if;
end $$;
reset role;
