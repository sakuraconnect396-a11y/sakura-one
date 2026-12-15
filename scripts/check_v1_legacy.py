"""Print a read-only catalog comparison. No connection, credentials or application rows."""
from pathlib import Path
import re

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/legacy_catalog_schema.sql'


def build(source):
    values = []
    tables = re.findall(r'^create table public\."([a-z0-9_]+)" \(\n(.*?)^\);', source, re.M | re.S)
    if len(tables) != 16 or len(tables) != len(set(name for name, _ in tables)):
        raise ValueError('Review the legacy table inventory before proceeding')
    for name, body in tables:
        for line in body.splitlines():
            match = re.fullmatch(r'  "([a-z0-9_]+)" (timestamp with time zone|time without time zone|uuid|date|integer|bigint|boolean|text|numeric|jsonb)( .*)?', line.rstrip(','))
            if not match:
                raise ValueError(f'Unrecognized column in {name}')
            column, kind, _ = match.groups()
            required = str(line.rstrip(',').endswith(' not null')).lower()
            generated = str(' generated always ' in line).lower()
            values.append(f"('{name}','{column}','{kind}',{required},{generated})")
    if len(values) != 137:
        raise ValueError("Review the legacy column inventory before proceeding")
    return """with expected(tbl,col,kind,required,generated) as (values
""" + ',\n'.join(values) + """
), actual as (
 select c.relname::text tbl, a.attname::text col,
        pg_catalog.format_type(a.atttypid,a.atttypmod) kind,
        a.attnotnull required, a.attgenerated<>'' generated
 from pg_catalog.pg_class c join pg_catalog.pg_attribute a on a.attrelid=c.oid
 where c.relnamespace='public'::regnamespace and c.relkind in ('r','p')
 and c.relname in (select tbl from expected) and a.attnum>0 and not a.attisdropped
), differences as (
 select tbl||'.'||col item, case when a.col is null then 'missing'
   when e.col is null then 'extra' else 'type_nullability_or_generation' end issue
 from expected e full join actual a using(tbl,col)
 where (e.kind,e.required,e.generated) is distinct from (a.kind,a.required,a.generated)
 union all
 select distinct tbl,'missing_table_or_rls' from expected e where not exists (
  select 1 from pg_catalog.pg_class c where c.relnamespace='public'::regnamespace
  and c.relname=e.tbl and c.relkind in ('r','p') and c.relrowsecurity)
)
select (select count(*) from expected) as expected_columns,
 coalesce(jsonb_agg(jsonb_build_array(item,issue) order by item),'[]') as differences
from differences;"""


if __name__ == '__main__':
    print(build(FIXTURE.read_text(encoding='utf8')))
