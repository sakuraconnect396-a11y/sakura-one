"""Replay the reviewed beta schema locally; no live rows or credentials."""
import sys,tempfile,json
from pathlib import Path
import note_image_native_beta116_v1 as N
import fee_native_beta112_v1 as F
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
R.SQL=(ROOT/'scripts/chat_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def baseline(c,old=False):
    N.baseline(c)
    F.draft(c,'team_note_images_v1')
    F.draft(c,'note_image_edge_v1')
    F.draft(c,'team_polls_052')
    F.draft(c,'team_messages_052')
    scoped=(ROOT/'drafts/chat_scoped_dispatch_v1.sql').read_text()
    cutover=(ROOT/'drafts/chat_legacy_cutover_state_v1.sql').read_text()
    if old:
        scoped=scoped[:scoped.index('-- Exact, read-only acknowledgement.')]+scoped[scoped.index('revoke all on function private.chat_dispatch_target_v1'): ]
        cutover='\n'.join(line for line in cutover.split('\n') if 'get_chat_dispatch_receipt_v1' not in line)
    c.execute(scoped);c.execute(cutover)
    F.draft(c,'chat_team_readonly_v1')
def verify(bin_dir):
    sys.path.insert(0,str(ROOT/'scripts'))
    from generate_chat_receipt_guard_v1 import make,BEFORE,AFTER
    with tempfile.TemporaryDirectory(prefix='chat-receipt-') as d:
        path=Path(d)
        ref=R.Cluster(bin_dir,path/'reference'); trial=R.Cluster(bin_dir,path/'trial')
        baseline(ref); baseline(trial,old=True)
        before=trial.snapshot(path/'before.json'); after=ref.snapshot(path/'after.json')
        assert trial.digest(path/'before.digest').replace('\t',':')==BEFORE
        assert ref.digest(path/'after.digest').replace('\t',':')==AFTER
        sql=make(False)
        trial.execute("grant execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) to anon")
        trial.execute(sql,"Chat receipt catalog mismatch: before")
        trial.execute("revoke execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) from anon")
        assert trial.snapshot(path/'before-rollback.json')==before
        pos=sql.rindex('do $chat_guard$ begin')
        trial.execute(sql[:pos]+"grant execute on function public.get_chat_dispatch_receipt_v1(uuid,uuid) to anon;\n"+sql[pos:],"Chat receipt catalog mismatch: after")
        assert trial.snapshot(path/'after-rollback.json')==before
        trial.execute(sql)
        assert trial.snapshot(path/'trial-after.json')==after
        print('PASS independent old/new native catalogs and guard rollback; RLS separately')
if __name__=='__main__' and '--verify' in sys.argv:
    verify(Path(sys.argv[1]))
elif __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='chat-native-') as d:
        c=R.Cluster(Path(sys.argv[1]),Path(d)/'db')
        baseline(c,old='--old' in sys.argv)
        c.execute("set local search_path=pg_catalog,public; copy (select encode(convert_to(jsonb_agg(jsonb_build_object('component',component,'digest',md5(contract::text)) order by component collate \"C\")::text,'UTF8'),'hex') from ("+R.SQL+") s) to '"+d+"/catalog.hex';")
        rows=json.loads(bytes.fromhex((Path(d)/'catalog.hex').read_text().strip()).decode())
        Path(sys.argv[2]).write_text(json.dumps(rows))
        print(len(rows), c.digest(Path(d)/'digest'))
