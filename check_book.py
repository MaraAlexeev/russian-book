"""Check rendered internal links, anchors, example data and required book assets."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit, parse_qs
import json, re

root = Path('_book').resolve()
data = json.loads(Path('assets/nouns.js').read_text().split('=',1)[1].strip().removesuffix(';'))
for key, row in data.items():
    assert len(row['forms']) == 12 and row['sg'] and row['pl'], key
    assert row['forms'][0].replace('́','').replace('ё','е') == key
    for word in row['forms']:
        count = len(re.findall('[аеёиоуыэюя]', word))
        assert count and (count == 1 or word.count('ё') + word.count('́') == 1), word
        assert not re.search(r'(?<![аеёиоуыэюя])́', word), word

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links = set(), []
        self.feed(path.read_text())
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag in ('a','link','script','img'):
            url = attrs.get('href') or attrs.get('src')
            if url:
                self.links.append(url)

pages = {p:Page(p) for p in root.rglob('*.html') if 'site_libs' not in p.parts}
assert root/'index.html' in pages and root/'compare.html' in pages
for path, page in pages.items():
    for link in page.links:
        u = urlsplit(link)
        if u.scheme or u.netloc:
            continue
        target = (path.parent/unquote(u.path)).resolve() if u.path else path
        if target.is_dir():
            target /= 'index.html'
        assert target.is_relative_to(root) and target.exists(), (path,link)
        if u.fragment and target in pages:
            assert unquote(u.fragment) in pages[target].ids, (path,link)
        for k,v in parse_qs(u.query).items():
            if k in ('left','right'):
                assert v[0] in data, link
for asset in ['book.css','nouns.js','mark.js','compare.js']:
    assert (root/'assets'/asset).read_bytes()==(Path('assets')/asset).read_bytes()
print(f'Checked {len(pages)} pages and {len(data)} complete noun tables.')
