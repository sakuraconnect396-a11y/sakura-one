"""Emit existing archived rehearsal SQL, not a live schema or migration."""
import json
import beta155_scale_native as scale
import ranking_native_cutover_v1 as ranking

class SQLCollector:
    def __init__(self):
        self.queries = []
    def execute(self, sql):
        self.queries.append(sql)
    def replay(self):
        ranking.Cluster.replay(self)

def main():
    collector = SQLCollector()
    scale.P.baseline(collector)
    for file in ('tests/fixtures/historical_beta_legacy_rpc_v1.sql',
                 'drafts/protect_historical_competition_rankings.sql',
                 'drafts/historical_team_records_v1.sql',
                 'drafts/historical_default_open_v1.sql',
                 'drafts/former_athlete_read_live_v1.sql'):
        collector.execute((scale.ROOT / file).read_text())
    collector.execute('grant execute on function public.accept_invite(uuid),public.create_invite(uuid,uuid,text),public.revoke_invite(uuid) to service_role;')
    collector.execute((scale.ROOT / 'drafts/reviewed_exit_live_v1.sql').read_text())
    print(json.dumps(collector.queries))

if __name__ == '__main__':
    main()
