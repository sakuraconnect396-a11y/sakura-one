"""Apply the candidate on the isolated beta catalog, then rerun album RPC/RLS tests."""
import sys
from pathlib import Path
import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from build_revocation_v1 import CATALOG, PINS, render, restore


def exercise(directory, port, album_test):
    with psycopg.connect(host=str(directory), port=port, dbname='postgres',
                         user='postgres', autocommit=True) as db:
        db.execute('set search_path=public,pg_catalog')
        def digest():
            return db.execute(CATALOG).fetchone()[0]
        before = digest()
        assert before not in PINS.values()
        # No external inputs. A different catalog hash is expected for the replay.
        db.execute(render('beta', True).replace(PINS['beta'], before))
        after = digest()
        assert after != before
        album_test()
        db.execute(restore('beta',after,True).replace(PINS['beta'],before))
        assert digest() == before
        print('PASS beta replay with guarded links, album checks and catalog recovery')
