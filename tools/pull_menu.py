# Забрать меню, опубликованное через админку, в репо: data/menu.json + новые фото + лента в index.html.
# ЗАПУСКАТЬ ПЕРЕД любой заливкой index.html в облако, иначе правки из админки затрутся.
import json, pathlib, subprocess, sys, urllib.request
root = pathlib.Path(__file__).resolve().parent.parent
BASE = 'https://izdatelstvo.rest/development/'
raw = urllib.request.urlopen(BASE + 'data/menu.json?nocache').read()
m = json.loads(raw)
(root / 'data/menu.json').write_bytes(raw)
for it in m['items']:
    f = root / it['img']
    if not f.exists():
        f.write_bytes(urllib.request.urlopen(BASE + it['img']).read()); print('фото', it['img'])
subprocess.run([sys.executable, '-I', str(root / 'tools/regen_feed.py')], check=True)
print('меню от', m.get('saved', '?'), '—', len(m['items']), 'позиций')
