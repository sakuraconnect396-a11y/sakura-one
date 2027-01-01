-- Transaction-scoped migration comparison. Disposable databases only.
-- No row values, keys or credentials in diagnostics. Always qualify application objects.
create temporary table expected315(
  origin text, ns text, rel text, pk text, primary key(origin,ns,rel)
) on commit drop;
create temporary table before315(
  origin text, ns text, rel text, columns_sql text, signature text, primary key(origin,ns,rel)
) on commit drop;
create temporary table rows315(
  origin text, ns text, rel text, key_digest bytea, record_digest bytea,
  primary key(origin,ns,rel,key_digest)
) on commit drop;

create function pg_temp.preserve315(src text, capture boolean) returns void
language plpgsql security invoker set search_path=pg_catalog,pg_temp set timezone='UTC' set datestyle='ISO, YMD' as $$
declare
 r record; key_sql text; pk_actual text; names text; signature_now text;
 snapshot record; delta boolean; statement text; tbl regclass;
begin
 if src is null or src not in ('production','beta') or capture is null
 or current_setting('sakura.fixture315',true) is distinct from src
 or (select count(*) from expected315 where origin=src) <> (case when src='production' then 35 else 103 end)
 then raise exception 'fixture or source mismatch'; end if;
 if capture and exists(table before315) then raise exception 'already captured'; end if;
 if not capture and (select count(*) from before315 where origin=src) <>
    (select count(*) from expected315 where origin=src) then raise exception 'missing baseline'; end if;
 for r in select * from expected315 where origin=src order by ns,rel loop
   tbl:=to_regclass(format('%I.%I',r.ns,r.rel));
   if tbl is null or row_security_active(tbl) then raise exception 'missing or filtered relation %',r.rel; end if;
   execute format('lock table %I.%I in share mode nowait',r.ns,r.rel);
   select string_agg(a.attname,',' order by k.ord),string_agg(quote_ident(a.attname),',' order by k.ord)
     into pk_actual,key_sql from pg_index i cross join lateral unnest(i.indkey) with ordinality k(att,ord)
     join pg_attribute a on a.attrelid=tbl and a.attnum=k.att
     where i.indrelid=tbl and i.indisprimary and i.indisvalid and k.ord<=i.indnkeyatts;
   if pk_actual is distinct from r.pk then raise exception 'key mismatch %',r.rel; end if;
   if capture then
     select string_agg(quote_ident(attname),',' order by attnum),
            string_agg(format('%I:%s:%s',attname,atttypid,atttypmod),',' order by attnum)
       into names,signature_now from pg_attribute where attrelid=tbl and attnum>0 and not attisdropped;
     insert into before315 values(src,r.ns,r.rel,names,signature_now);
   else
     select * into strict snapshot from before315 where origin=src and ns=r.ns and rel=r.rel;
     names:=snapshot.columns_sql;
     select string_agg(format('%I:%s:%s',attname,atttypid,atttypmod),',' order by attnum)
       into signature_now from pg_attribute where attrelid=tbl and attnum>0 and not attisdropped
       and quote_ident(attname)=any(string_to_array(names,','));
     if signature_now is distinct from snapshot.signature then raise exception 'column drift %',r.rel; end if;
   end if;
   statement:=format('select sha256(convert_to(row(%s)::text,''UTF8'')) as k,
      sha256(convert_to(row(%s)::text,''UTF8'')) as v from %I.%I',key_sql,names,r.ns,r.rel);
   if capture then
     execute 'insert into rows315 select $1,$2,$3,k,v from ('||statement||') s' using src,r.ns,r.rel;
   else
     execute 'select exists(select from ('||statement||') t full join
       (select key_digest,record_digest from rows315 where origin=$1 and ns=$2 and rel=$3) b
       on t.k=b.key_digest where t.v is distinct from b.record_digest)' into delta using src,r.ns,r.rel;
     if delta then raise exception 'record drift %',r.rel; end if;
   end if;
 end loop;
end$$;
