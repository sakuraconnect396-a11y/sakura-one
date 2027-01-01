-- Disposable fixture only. No Auth export or live identifiers.
create role family315;
create role guest315;
create schema stage315;
create schema merged315;
revoke all on schema stage315,merged315 from public;
grant usage on schema merged315 to family315;
create table stage315.source_data(
 origin text check(origin in ('production','beta')), team int, athlete int,
 guardian int not null, active boolean not null, shared boolean not null, log_id int,
 detail text not null, fee_id int not null, month date not null,
 amount int not null, paid boolean not null, sibling int,
 primary key(origin,team,athlete,log_id)
);
-- Deliberate collisions: same team, athlete, parent, diary and invoice identifiers.
insert into stage315.source_data values
 ('production',1,1,10,true,true,7,'old',9,'2027-01-01',5000,true,null),
 ('production',1,1,10,true,true,8,'old second',9,'2027-01-01',5000,true,null),
 ('beta',1,1,10,false,true,7,'new',9,'2027-01-01',4500,false,500),
 ('beta',1,2,10,true,true,8,'sibling',10,'2027-01-01',3000,true,500),
 ('beta',1,3,11,true,false,11,'other family',12,'2027-01-01',4000,false,0),
 ('beta',2,1,12,true,true,7,'other club',9,'2027-01-01',5000,true,0);
create table merged315.links(origin text,team int,athlete int,guardian int,active boolean not null,shared boolean not null,
 primary key(origin,team,athlete,guardian));
create table merged315.logs(origin text,team int,athlete int not null,log_id int,detail text not null,
 primary key(origin,team,log_id));
create table merged315.fees(origin text,team int,athlete int not null,fee_id int,month date not null,
 amount int not null,paid boolean not null,sibling int,primary key(origin,team,fee_id),
 unique(origin,team,athlete,month));
-- Source and UID come from a trusted session mapping, never from a browser parameter.
create table stage315.sessions(actor name primary key,origin text not null,guardian int not null);
create role old315 in role family315;
create role beta315 in role family315;
create role other315 in role family315;
insert into stage315.sessions values ('old315','production',10),('beta315','beta',10),('other315','beta',11);
create function merged315.allowed(o text,t int,a int,diary boolean) returns boolean
 language sql stable security definer set search_path='' as $$
 select exists(select from stage315.sessions s join merged315.links l using(origin,guardian)
 where s.actor=session_user and l.origin=o and l.team=t and l.athlete=a and l.active and (not diary or l.shared))
$$;
revoke all on function merged315.allowed from public;
grant execute on function merged315.allowed to family315;
alter table merged315.logs enable row level security;
alter table merged315.fees enable row level security;
grant select on merged315.logs,merged315.fees to family315;
create policy own_log on merged315.logs for select to family315 using(merged315.allowed(origin,team,athlete,true));
create policy own_fee on merged315.fees for select to family315 using(merged315.allowed(origin,team,athlete,false));
create function stage315.replay() returns void language plpgsql as $$
begin
 lock table stage315.source_data in share mode;
 insert into merged315.links select distinct origin,team,athlete,guardian,active,shared from stage315.source_data on conflict do nothing;
 insert into merged315.logs select origin,team,athlete,log_id,detail from stage315.source_data on conflict do nothing;
 insert into merged315.fees select distinct origin,team,athlete,fee_id,month,amount,paid,sibling from stage315.source_data on conflict do nothing;
 if exists(
  with expected as (select distinct origin,team,athlete,guardian,active,shared from stage315.source_data)
  (table expected except all table merged315.links) union all (table merged315.links except all table expected)
 ) or exists(
  with expected as (select origin,team,athlete,log_id,detail from stage315.source_data)
  (table expected except all table merged315.logs) union all (table merged315.logs except all table expected)
 ) or exists(
  with expected as (select distinct origin,team,athlete,fee_id,month,amount,paid,sibling from stage315.source_data)
  (table expected except all table merged315.fees) union all (table merged315.fees except all table expected)
 ) then raise exception 'snapshot mismatch' using errcode='PT409'; end if;
end$$;
revoke all on function stage315.replay from public;
select stage315.replay();
select stage315.replay();
-- No identity inference. Keep same-month collisions for review; never bill from staging.
create view stage315.pending_fees as
 select team,athlete,month from merged315.fees group by team,athlete,month
 having count(distinct origin)>1;
do $$begin
 assert (select count(*)=1 from stage315.pending_fees);
 assert exists(select from stage315.pending_fees where team=1 and athlete=1);
end$$;
do $$begin
 assert (select count(*)=5 and sum(amount)=21500 from merged315.fees);
 assert (select count(*)=6 from merged315.logs);
 begin
  insert into stage315.source_data values('beta',3,1,12,true,true,12,'extra',14,'2027-01-01',1,false,0);
  update stage315.source_data set amount=0 where origin='production';
  perform stage315.replay();
  raise exception 'drift accepted';
 exception when sqlstate 'PT409' then null;end;
 assert not exists(select from merged315.logs where team=3);
 assert (select amount=5000 and paid and sibling is null from merged315.fees where origin='production');
end$$;
set session authorization old315;
do $$begin
 assert session_user='old315' and current_user=session_user;
 assert not has_schema_privilege(current_user,'stage315','usage');
end$$;
do $$begin
 assert (select array_agg(detail order by log_id)=array['old','old second'] from merged315.logs);
 assert (select array_agg(amount)=array[5000] from merged315.fees);
 begin update merged315.fees set paid=true;raise exception 'edit allowed';exception when insufficient_privilege then null;end;
end$$;
set session authorization postgres;
set session authorization beta315;
do $$begin
 assert session_user='beta315' and current_user=session_user;
 assert not has_schema_privilege(current_user,'stage315','usage');
end$$;
do $$begin
 assert (select array_agg(detail)=array['sibling'] from merged315.logs);
 assert (select array_agg(amount)=array[3000] from merged315.fees);
end$$;
set session authorization postgres;
set session authorization other315;
do $$begin
 assert session_user='other315' and current_user=session_user;
 assert not has_schema_privilege(current_user,'stage315','usage');
end$$;
do $$begin
 assert not exists(table merged315.logs); -- linked family without diary consent
 assert (select array_agg(amount)=array[4000] from merged315.fees);
end$$;
set session authorization postgres;
do $$begin assert current_user='postgres'; end$$;
update merged315.links set shared=false where origin='beta' and guardian=10;
set session authorization beta315;
do $$begin
 assert not exists(table merged315.logs);
 assert (select array_agg(amount)=array[3000] from merged315.fees);
end$$;
set session authorization postgres;
delete from stage315.sessions where actor='beta315';
set session authorization beta315;
do $$begin
 assert session_user='beta315' and current_user=session_user;
 assert not has_schema_privilege(current_user,'stage315','usage');
end$$;
do $$begin
 assert not exists(table merged315.logs);
 assert not exists(table merged315.fees);
end$$;
set session authorization postgres;
set session authorization guest315;
do $$begin
 assert session_user='guest315' and current_user=session_user;
 assert not has_schema_privilege(current_user,'stage315','usage');
end$$;
do $$begin
 begin perform 1 from merged315.logs;raise exception 'guest allowed';exception when insufficient_privilege then null;end;
end$$;
set session authorization postgres;
