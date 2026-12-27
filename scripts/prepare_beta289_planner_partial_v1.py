"""Exact beta288: preserve the coach planner's incomplete-practice warning across pagination."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='29f39e2adc072237d9f4f5b626d36917f4a3520cb43c0481333b71bd0ba12f0b'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('<p id="menuStatus23" role="status"></p>','<p id="menuStatus23" role="status"></p>\n<button hidden id="refreshMenus23" class="soft" type="button">一覧を更新</button>')
rep('<button id="menuMore25" class="soft" type="button" hidden>さらに表示</button>\n<button hidden id="refreshMenus23" class="soft" type="button">一覧を更新</button>','<button id="menuMore25" class="soft" type="button" hidden>さらに表示</button>')
rep('let plannerPractices47=[];','let plannerPractices47=[],plannerPracticesLoaded289=false;')
rep('plannerRows26=[];plannerPractices47=[];','plannerRows26=[];plannerPractices47=[];plannerPracticesLoaded289=false;')
rep('append?plannerPractices47:practiceDays47(team,plannerIso26(first),plannerIso26(end),()=>generation===menuGeneration23).catch(()=>null)','append?(plannerPracticesLoaded289?plannerPractices47:null):practiceDays47(team,plannerIso26(first),plannerIso26(end),()=>generation===menuGeneration23).catch(error=>{if(error.isAccessError||error.isKnownAuthError)throw error;return null;})')
rep('plannerPractices47=practices||[];','plannerPracticesLoaded289=Array.isArray(practices);\n    plannerPractices47=plannerPracticesLoaded289?practices:[];')
rep("button.hidden=!!practices;\n    status.textContent=!practices?'練習予定を取得できませんでした。一覧を更新してください。':count","button.hidden=plannerPracticesLoaded289;\n    status.textContent=!plannerPracticesLoaded289?'練習予定を取得できませんでした。取得できた練習メニューのみ'+plannerRows26.length+'件を表示しています。一覧を更新してください。':count")
rep("if(generation===menuGeneration23)button.hidden=false;\n    if(generation===menuGeneration23)status.textContent=error.isAccessError?error.message:'練習メニューを取得できませんでした。時間をおいて再度お試しください。';","if(generation===menuGeneration23){\n      if(error.isAccessError||error.isKnownAuthError)clearMenuList23();\n      button.hidden=false;\n      status.textContent=error.isAccessError||error.isKnownAuthError?error.message:'練習メニューを取得できませんでした。時間をおいて再度お試しください。';\n    }")
rep('更新288','更新289')
p.write_text(x)
