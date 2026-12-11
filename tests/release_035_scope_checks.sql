-- The combined candidate now installs the canonical venue-aware save contract.
do $$begin
 if to_regprocedure('public.shared_distance_ranking(uuid,date,date,text,text,uuid)') is null or to_regprocedure('public.create_training_diary_with_venue(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid)') is null then raise exception 'missing canonical ranking or diary RPC'; end if;
end $$;
