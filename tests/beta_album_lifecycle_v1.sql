\set ON_ERROR_STOP on
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
end $$;
select set_config('test.team', :'team',true),set_config('test.album', :'album',true),set_config('request.jwt.claim.sub', :'coach',true);
do $$
declare u uuid:=auth.uid(); v jsonb; i uuid; p text;
begin
 v:=public.reserve_album_upload_v1(current_setting('test.team')::uuid,current_setting('test.album')::uuid,'photo','test.jpg',1024);
 i:=(v->>'id')::uuid; p:=v->>'path';
 if not exists(select 1 from public.album_media where id=i and upload_state='pending') then raise exception 'Reservation not pending'; end if;
 begin
 perform private.finalize_album_upload_v1(i,gen_random_uuid());
 raise exception 'Wrong identity accepted';
 exception when insufficient_privilege then null;
 end;
 if private.finalize_album_upload_v1(i,u) then raise exception 'Missing object accepted'; end if;
 insert into storage.objects(bucket_id,name,metadata) values('sakura-albums',p,jsonb_build_object('size',1023,'mimetype','image/jpeg'));
 if private.finalize_album_upload_v1(i,u) then raise exception 'Wrong size accepted'; end if;
 update storage.objects set metadata=jsonb_build_object('size',1024,'mimetype','text/plain') where bucket_id='sakura-albums' and name=p;
 if private.finalize_album_upload_v1(i,u) then raise exception 'Wrong MIME accepted'; end if;
 update storage.objects set metadata=jsonb_build_object('size',1024,'mimetype','image/jpeg') where bucket_id='sakura-albums' and name=p;
 update public.album_media set created_at=now()-interval '25 hours' where id=i;
 if private.finalize_album_upload_v1(i,u) then raise exception 'Expired reservation accepted'; end if;
 update public.album_media set created_at=now() where id=i;
 if not private.finalize_album_upload_v1(i,u) then raise exception 'Valid metadata rejected'; end if;
 if not private.finalize_album_upload_v1(i,u) then raise exception 'Finalize retry failed'; end if;
 if private.release_album_quota_v1(i) then raise exception 'Ready object quota released'; end if;
 if private.request_album_delete_v1(i) is distinct from p then raise exception 'Wrong delete path'; end if;
 if private.release_album_quota_v1(i) then raise exception 'Quota released before object deletion'; end if;
 delete from storage.objects where bucket_id='sakura-albums' and name=p;
 if not private.release_album_quota_v1(i) then raise exception 'Quota release failed'; end if;
 if not private.release_album_quota_v1(i) then raise exception 'Delete retry failed'; end if;
 -- Verify each iPhone format independently using synthetic metadata.
 for p in select unnest(array['image/heic','image/heif']) loop
 v:=public.reserve_album_upload_v1(current_setting('test.team')::uuid,current_setting('test.album')::uuid,'photo','iphone-photo',1024);
 i:=(v->>'id')::uuid;
 insert into storage.objects(bucket_id,name,metadata) values('sakura-albums',v->>'path',jsonb_build_object('size',1024,'mimetype',p));
 if not private.finalize_album_upload_v1(i,u) then raise exception 'iPhone format rejected: %',p; end if;
 end loop;
end $$;
rollback;
\echo PASS: simulated album lifecycle
