begin;
create function private.validate_reflection_answers_052(fields jsonb, answers jsonb, submitting boolean)
returns jsonb language plpgsql immutable security invoker set search_path='' as $$
declare f jsonb; v jsonb; k text; seen text[]:=array[]::text[]; cleaned jsonb:='{}'::jsonb;
begin
 if jsonb_typeof(fields) is distinct from 'array' or jsonb_typeof(answers) is distinct from 'object' or submitting is null then raise exception 'Invalid reflection'; end if;
 for f in select value from jsonb_array_elements(fields) loop
  k:=f->>'id';
  if k is null or k !~ '^[a-zA-Z0-9_-]{1,80}$' or k=any(seen) or coalesce(f->>'mode','') not in ('hidden','optional','required') or coalesce(f->>'type','') not in ('text','rating') then raise exception 'Invalid field'; end if;
  seen:=array_append(seen,k);
  if f->>'mode'='hidden' then continue; end if;
  v:=answers->k;
  if v is null or v='null'::jsonb or (jsonb_typeof(v)='string' and btrim(v#>>'{}')='') then
   if submitting and f->>'mode'='required' then raise exception 'Required field missing'; end if;
   continue;
  end if;
  if f->>'type'='text' then
   if jsonb_typeof(v)<>'string' or length(v#>>'{}')>10000 then raise exception 'Invalid text'; end if;
   v:=to_jsonb(btrim(v#>>'{}'));
  else
   if jsonb_typeof(v)<>'number' then raise exception 'Invalid rating'; end if;
   if (v::text)::numeric not between 1 and 5 or trunc((v::text)::numeric)<>(v::text)::numeric then raise exception 'Invalid rating'; end if;
  end if;
  cleaned:=cleaned||jsonb_build_object(k,v);
 end loop;
 return cleaned;
end $$;
revoke all on function private.validate_reflection_answers_052(jsonb,jsonb,boolean) from public,anon,authenticated;
-- Internal helper only; write RPC and grants intentionally not yet enabled.
commit;
