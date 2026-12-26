"""Patch exact public Beta230 source; no Auth, SQL or live database changes."""
from pathlib import Path
import hashlib,sys
src,dst=map(Path,sys.argv[1:3])
b=src.read_bytes()
assert hashlib.sha256(b).hexdigest()=='e5597a1ab36a6f2d987933764f5637a0157c9690a84b34a3815945f0c909960c'
s=b.decode()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
replace("""            const feedback=document.createElement('p');feedback.setAttribute('role','status');
            cancel.onclick=()=>{item.append(remove);form.remove();edit.disabled=false;syncHistoryActions();};
            const fields=document.createElement('div');""","""            const feedback=document.createElement('p');feedback.setAttribute('role','status');
            let uncertain231=false,checking231=false;
            const check231=scheduleElement037('button','保存状況を確認する');
            check231.type='button';check231.className='soft';check231.hidden=true;
            const actual231=document.createElement('div');actual231.className='diary-receipt231';actual231.hidden=true;
            actual231.setAttribute('aria-live','polite');
            cancel.onclick=()=>{
              if(checking231)return;
              if(uncertain231&&!confirm('入力中の内容を閉じ、サーバーに保存されている日誌を読み直します。入力中の内容は消えます。よろしいですか？'))return;
              item.append(remove);form.remove();edit.disabled=false;
              if(uncertain231){remove.querySelector('button').disabled=true;syncHistoryActions();if(section.hidden)section.open=false;refreshLogs92();ensureOwnTrend();void Promise.all([load(),loadTotals(),loadGraph()]);}
              else syncHistoryActions();
            };
            check231.onclick=async()=>{
              if(!current()||!form.isConnected||!uncertain231||checking231)return;
              checking231=true;check231.disabled=true;cancel.disabled=true;
              actual231.hidden=true;actual231.replaceChildren();
              feedback.textContent='保存されている日誌を確認中…';
              try{
                const rows=await request('/rest/v1/training_logs?'+new URLSearchParams({id:'eq.'+row.id,team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,select:'id,team_id,athlete_id,log_date,detail,session_kind,duration_minutes,distance_km,intensity',limit:'2'}));
                if(!current()||!form.isConnected)return;
                if(!Array.isArray(rows)||rows.length!==1||rows[0]?.id!==row.id||rows[0].team_id!==team||rows[0].athlete_id!==athlete.id||!dateValid(rows[0].log_date)||typeof rows[0].detail!=='string')throw Error();
                const recorded=rows[0],parts=splitFeeling115(recorded.detail),training=readDiary98(parts[0]);
                actual231.append(scheduleElement037('strong','現在保存されている日誌（主な項目）'),scheduleElement037('p',familyDateLabelV1(recorded.log_date)+' ／ '+(sessionKinds039[recorded.session_kind]||'時間帯の指定なし')));
                const body=scheduleElement037('p',training.body);body.className='family-diary-text-v1';if(training.kind)body.prepend(diaryTag98(training.kind),document.createElement('br'));actual231.append(body);
                showFeeling115(actual231,parts[1]);
                for(const [label,value,unit] of [['実走距離',recorded.distance_km,' km'],['練習時間',recorded.duration_minutes,'分'],['練習強度',recorded.intensity,'/10']])actual231.append(scheduleElement037('p',label+'：'+(value==null?'未入力':String(value)+unit)));
                actual231.hidden=false;
                feedback.textContent='現在保存されている主な項目を表示しました。入力は残しています。詳しい項目も含めて確認するには、編集を閉じて日誌を再取得してください。';
              }catch(e){
                if(current()&&form.isConnected)feedback.textContent='現在の日誌を確認できませんでした。通信や所属を確認してから、もう一度確認してください。入力は残しています。';
              }finally{checking231=false;check231.disabled=false;cancel.disabled=false;}
            };
            const fields=document.createElement('div');""")
replace("form.append(date,...sessionFields.nodes,category98.wrap,detail,feeling.label,distance.root,environment.root,scores.root,fields,hint,save,remove,cancel,feedback);item.append(form);syncHistoryActions();","form.append(date,...sessionFields.nodes,category98.wrap,detail,feeling.label,distance.root,environment.root,scores.root,fields,hint,save,remove,cancel,feedback,check231,actual231);item.append(form);syncHistoryActions();")
replace("if(metricsLoading182||metricsLoaded182||!current()||!form.isConnected)return;","if(metricsLoading182||metricsLoaded182||uncertain231||!current()||!form.isConnected)return;")
replace("ev.preventDefault();if(!current()||deleting||metricsLoading182||save.disabled)return;","ev.preventDefault();if(!current()||!form.isConnected||deleting||metricsLoading182||uncertain231||save.disabled)return;")
replace("""              }catch(e){if(current())feedback.textContent='変更結果を確認できませんでした。'+e.message;}
              finally{form.inert=false;if(current()){save.disabled=false;cancel.disabled=false;}}
""","""              }catch(e){
                if(current()&&form.isConnected){
                  if(['22023','23514','23503','22P02'].includes(e.code)&&!e.isAccessError){
                    feedback.textContent='変更を保存できませんでした。入力内容をご確認ください。'+e.message;
                  }else{
                    uncertain231=true;
                    remove.querySelector('button').disabled=true;metricRetry182.button.disabled=true;
                    check231.hidden=false;cancel.textContent='編集を閉じて日誌を再取得';
                    feedback.textContent='変更が保存されたか確認できません。入力内容は残しています。二重送信や別の変更の上書きを防ぐため、保存状況を確認してください。';
                  }
                  feedback.focus();
                }
              }
              finally{form.inert=false;if(current()&&form.isConnected){save.disabled=uncertain231;cancel.disabled=false;}}
""")
replace(".family-diary-card-v1 .family-diary-text-v1{white-space:pre-wrap}",".family-diary-card-v1 .family-diary-text-v1{white-space:pre-wrap}\n.diary-receipt231{border:1px solid #d6a1b7;border-radius:12px;background:#fff0f6;padding:12px;overflow-wrap:anywhere}\n.diary-receipt231 strong{color:#762347}\n.diary-receipt231[hidden]{display:none}")
if '--release231' in sys.argv[3:]:
    replace('β版 0.52（更新230）','β版 0.52（更新231）')
dst.write_text(s)
print(hashlib.sha256(dst.read_bytes()).hexdigest())
