"""Exact beta296: distinguish closure site scope and affected linked children."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='094447158da48f67c364c371a0af3ed052cea712a9fdd57d4a2ba140b5f7b11c'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:110],x.count(a))
 x=x.replace(a,b)
rep("content.linkedChildren114=athletes.filter(a=>a.status==='active').map(a=>({team,id:a.id}));","content.linkedChildren114=athletes.filter(a=>a.status==='active').map(a=>({team,id:a.id,name:a.name}));")
rep("""    const notices=[];
    for(const b of breaks){
     if(!b.calendar_closure||b.calendar_location_id&&!links.some(l=>l.location_id===b.calendar_location_id&&children.some(c=>c.team===id&&c.id===l.athlete_id)))continue;
     const name=sites.find(l=>l.id===b.calendar_location_id)?.name||'全拠点';
     const notice=scheduleElement037('p',(teams.length>1?teamLabel(id)+' ／ ':'')+b.title+' ／ '+name+'　'+b.event_date+(b.end_date&&b.end_date!==b.event_date?' 〜 '+b.end_date:''));
     notice.className='break100';notice.style.overflowWrap='anywhere';notices.push(notice);
    }""","""    const notices=[],teamChildren297=children.filter(c=>c.team===id);
    for(const b of breaks){
     if(!b.calendar_closure)continue;
     const scoped297=b.calendar_location_id!=null;
     const affected297=scoped297?teamChildren297.filter(child=>links.some(l=>l.location_id===b.calendar_location_id&&l.athlete_id===child.id)):teamChildren297;
     if(!affected297.length)continue;
     const namedSite297=sites.find(l=>l.id===b.calendar_location_id)?.name;
     const name=scoped297?(typeof namedSite297==='string'&&namedSite297.trim()?namedSite297:'拠点名を確認できません'):'全拠点';
     const notice=scheduleElement037('p',(teams.length>1?teamLabel(id)+' ／ ':'')+b.title+' ／ '+name+'　'+b.event_date+(b.end_date&&b.end_date!==b.event_date?' 〜 '+b.end_date:''));
     notice.className='break100';notice.style.overflowWrap='anywhere';
     if(children.length>1){
      const subject=scheduleElement037('small','対象のお子さん：'+affected297.map(c=>typeof c.name==='string'&&c.name.trim()?c.name:'名前を確認できません').join(' ／ '));
      subject.style.display='block';notice.append(subject);
     }
     notices.push(notice);
    }""")
rep('更新296','更新297');p.write_text(x)
