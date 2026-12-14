"""Build a local, no-login verifier with the same parser as the watch diary."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-__HASH__' data:; style-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>SAKURA ONE ウォッチ記録の読み込み確認</title>
<style>body{font:1rem/1.55 system-ui,sans-serif;max-width:42rem;margin:1rem auto;padding:0 1rem}input,button{font:inherit;max-width:100%;margin:.6rem 0}output{display:block;margin-top:1rem;overflow-wrap:anywhere}small{color:#444}</style>
</head><body><main>
<h1>ウォッチ記録の読み込み確認</h1>
<p>これはアプリ本体ではありません。ファイルはこの画面の中だけで読み取り、送信も保存もしません。直前に読めたファイルとの照合はこの画面を閉じるまでです。日誌への保存や権限は検証できません。</p>
<label for="workout">GPX・TCX・FIT、または対応ファイル1つ入りのZIP</label><br>
<input id="workout" type="file" disabled><button id="clear" type="button">表示を消す</button>
<output id="result" aria-live="polite">確認ツールを準備中…</output>
<p id="diary" hidden></p>
<p id="comparison" role="status" hidden></p>
<p><small>検証対象: __COMMIT__</small></p>
</main><script type="module">__SCRIPT__</script></body></html>
"""


def js_data_url(data: bytes) -> str:
    return "data:text/javascript;base64," + b64encode(data).decode("ascii")


def build_inspector(commit: str) -> bytes:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Use a full source commit SHA")
    parser = (ROOT / "gps-file-import-051.mjs").read_text(encoding="utf-8")
    fit = js_data_url((ROOT / "fit-raw-reader-051.mjs").read_bytes())
    source = "'./fit-raw-reader-051.mjs"
    if parser.count(source) != 2:
        raise ValueError("Review FIT import paths before rebuilding the verifier")
    # A fragment on a data URL keeps the retry token outside its encoded body.
    parser = parser.replace(source + "?retry=", "'" + fit + "#retry=")
    parser = parser.replace(source + "'", "'" + fit + "'")
    url = json.dumps(js_data_url(parser.encode("utf-8")))
    script = """
const file=document.getElementById('workout'),result=document.getElementById('result'),diary=document.getElementById('diary');
const comparison=document.getElementById('comparison');
let generation=0,previous=null;
const idle='ファイルを選ぶと確認できます。';
function clearDiary(){diary.textContent='';diary.hidden=true;comparison.textContent='';comparison.hidden=true;}
document.getElementById('clear').onclick=()=>{generation++;previous=null;file.value='';clearDiary();result.textContent=idle;};
try{
 const {readWatchSelection,watchPreviewDuration,watchPreviewPace,watchDiaryId}=await import(__PARSER__);
 file.disabled=false;result.textContent=idle;
 file.onchange=async()=>{
  const picked=file.files?.[0],active=++generation;
  clearDiary();
  if(!picked){result.textContent=idle;return;}
  result.textContent='端末内で読み取り中…';
  try{
   const selected=await readWatchSelection(picked,{allowUnknownName:true,isCurrent:()=>active===generation});
   if(!selected||active!==generation)return;
   const {result:workout,kind,bytes}=selected;
   let id=null;
   try{id=await watchDiaryId(bytes,'offline-verifier','offline-verifier');}catch{}
   if(active!==generation)return;
   const pace=watchPreviewPace(workout);
   result.textContent=[kind.toUpperCase(),workout.date??'日付なし',workout.startTime?workout.startTime+'（日本時間）':'',
     workout.distanceKm===null?'距離は手入力':workout.distanceKm+' km',watchPreviewDuration(workout),pace?'平均ペース 約'+pace:''].filter(Boolean).join(' ／ ');
   diary.textContent='日誌の空欄に入る候補：練習日 '+(workout.date??'手入力')+' ／ 距離 '+(workout.distanceKm===null?'手入力':workout.distanceKm+' km')+' ／ 時間 '+
    (workout.durationMinutes===null?'手入力':workout.durationMinutes+'分（分単位）')+'。開始時刻やペースは保存しません。';
   diary.hidden=false;
   if(!id||previous){
    comparison.textContent=!id?'このブラウザではファイルの一致を照合できません。'
      :id===previous?'直前に読めたファイルと同じ元データです（ファイル名やZIP包装は問いません）。'
      :'直前に読めたファイルとは異なる元データです。同じ練習でも形式を変えて書き出すと一致しません。';
    comparison.hidden=false;
   }
   previous=id;
  }catch(e){
   if(active===generation){
    const known=e?.constructor?.name==='WatchImportError';
    result.textContent=known?e.message:'ファイルを読み込めませんでした。';
    if(!known)console.warn('watch-inspector: '+(e?.name??'Error'));
   }
  }finally{
   // Keep the selected file attached until WebKit has finished reading it.
   if(active===generation)file.value='';
  }
 };
}catch{result.textContent='このブラウザで確認ツールを開けませんでした。PCのブラウザで開いてください。';}
""".replace("__PARSER__", url)
    digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
    return TEMPLATE.replace("__COMMIT__", commit).replace("__HASH__", digest).replace("__SCRIPT__", script).encode("utf-8")


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("output", type=Path)
    args.add_argument("--commit", required=True)
    options = args.parse_args()
    with options.output.open("xb") as destination:
        destination.write(build_inspector(options.commit))
