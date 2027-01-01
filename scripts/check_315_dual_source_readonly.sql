select c.relname as t,string_agg(a.attname||':'||format_type(a.atttypid,a.atttypmod)||case when a.attnotnull then '!' else '' end,',' order by a.attname) as cols
from pg_class c
join pg_attribute a on c.oid=a.attrelid
where c.relnamespace='public'::regnamespace and c.relkind in ('r','p') and a.attnum>0 and not a.attisdropped
group by c.relname order by 1;
