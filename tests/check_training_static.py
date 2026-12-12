"""Run from repository root: python tests/check_training_static.py (requires Node)."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import subprocess
import tempfile

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.scripts = []
        self.inline = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'script':
            self.inline = not attrs.get('src') and attrs.get('type', '') in ('', 'text/javascript', 'application/javascript')
            if self.inline:
                self.scripts.append('')
    def handle_endtag(self, tag):
        if tag == 'script':
            self.inline = False
    def handle_data(self, data):
        if self.inline:
            self.scripts[-1] += data

page = Page()
html = Path('index.html').read_text(encoding='utf-8')
assert 'shared_distance_ranking' in html and 'create_training_diary_with_venue' in html and 'edit_training_diary_with_environment' in html and 'create_training_diary_with_environment' in html, 'Ranking requires canonical venue-aware diary endpoints'
page.feed(html)
duplicates = [key for key, count in Counter(page.ids).items() if count > 1]
assert not duplicates, duplicates
assert page.scripts, 'No inline JavaScript found'
with tempfile.TemporaryDirectory() as directory:
    for i, script in enumerate(page.scripts):
        path = Path(directory) / f'script{i}.js'
        path.write_text(script, encoding='utf-8')
        subprocess.run(['node', '--check', str(path)], check=True)
print('HTML IDs and inline JavaScript syntax passed')
