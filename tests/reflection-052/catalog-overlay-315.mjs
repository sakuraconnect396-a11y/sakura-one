// Shared by the empty-catalog and existing-member rehearsals.
import {PGlite} from '@electric-sql/pglite';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
export async function applyOverlay(db,read,checkBefore=async()=>{}){
  assert.ok(db instanceof PGlite);
  const betaFns = read('tests/calendar_314_beta_functions.sql');
  const start = betaFns.indexOf('create or replace function public.coach_practice_exclusions_118(');
  const end = betaFns.indexOf('create or replace function sakura_private.off_day_roster_111(',start);
  assert.ok(start>=0 && end>start);
  await db.exec(betaFns.slice(start,end));
  await checkBefore();
  await db.exec(`alter table auth.users add column email varchar,add column email_confirmed_at timestamptz,
    add column banned_until timestamptz,add column deleted_at timestamptz,add column is_anonymous boolean not null default false;
    set sakura.isolated_external_team_test='yes'; set sakura.isolated_joint_test='yes'`);
  const overlay = f=>db.exec(read('drafts/external_team_'+f+'_315_review.sql'));
  for (const f of ['provision','coaches','location_coaches','scope_entry','scoped_schedule','scoped_write','scope_change','coach_invites']) await overlay(f);
  await db.exec(read('drafts/practice_roster_v1.sql'));
  for(const f of ['scoped_event','scoped_menu']) await overlay(f);
  for(const name of ['check_makeup_events','decide_makeup','off_day_roster_111']){
    const a=betaFns.indexOf('create or replace function sakura_private.'+name+'(');
    const body=betaFns.slice(a).split('$$')[1];
    const hashes={check_makeup_events:'6d259025f343427fe0534e682265121b',
      decide_makeup:'b22ebdf40dd0db80aee9f4c299940893',off_day_roster_111:'059ac38da4204809c327c9b6d6e519c6'};
    assert.equal(createHash('md5').update(body).digest('hex'),hashes[name],name);
    const b=betaFns.indexOf('revoke all on function sakura_private.'+name+' from public,anon,authenticated;',a);
    assert.ok(a>=0 && b>a);
    await db.exec(betaFns.slice(a,betaFns.indexOf(';',b)+1));
  }
  await db.exec('grant execute on function sakura_private.decide_makeup to authenticated;');
  for(const f of ['scoped_makeup','scoped_event_edit','guidance']) await overlay(f);
  const body=f=>{
    const sql=read('drafts/'+f+'.sql').trim().split(/^begin;$/m);
    assert.equal(sql.length,2);
    assert.ok(sql[1].endsWith('commit;'));
    return sql[1].slice(0,-7);
  };
  await db.exec([read('drafts/combined_calendar_315_review.sql'),body('joint_attendance_269_review'),
    body('coach_lesson_memos_270_review'),read('drafts/calendar_314_scope.sql'),
    body('coach_practice_week_254_review'),'commit;'].join('\n'));
}
