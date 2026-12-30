# Заливка сайта в бакет: python -I tools/deploy.py  (перед этим — tools/pull_menu.py)
# Фото ленты — кэш на год (имя или ?v= меняются при замене), страницы и данные — no-cache. Сначала фото, index.html последним.
import hashlib, json, pathlib, subprocess, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
yc = pathlib.Path.home() / 'yandex-cloud/bin/yc.exe'
tok = subprocess.run([str(yc), '--profile', 'pizza', 'iam', 'create-token'], capture_output=True, text=True, check=True).stdout.strip()
BASE = 'https://storage.yandexcloud.net/izdatelstvo.rest/'
YEAR = 'public, max-age=31536000'
def req(method, key, data=None, **h):
    r = urllib.request.Request(BASE + key, data=data, method=method, headers={'X-YaCloud-SubjectToken': tok, **h})
    return urllib.request.urlopen(r, timeout=60)
def put(a):
    key, data, ct, cc = a
    try:
        r = req('HEAD', key)
        if r.headers['ETag'].strip('"') == hashlib.md5(data).hexdigest() and r.headers.get('Cache-Control') == cc: return 0
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
    req('PUT', key, data, **{'Content-Type': ct, 'Cache-Control': cc}); return 1
menu = json.loads((root / 'data/menu.json').read_text(encoding='utf-8'))
live = json.loads(urllib.request.urlopen('https://izdatelstvo.rest/pizza/data/menu.json?nocache').read())
if live.get('saved') != menu.get('saved'): raise SystemExit('в админке новое меню — сначала tools/pull_menu.py')
imgs = {it['img'] for it in menu['items']} | {it['img'].replace('.webp', '-640.webp') for it in menu['items'] if it.get('sm')}
page = (root / 'index.html').read_bytes()
dev = page.replace(b'<head>', b'<head><meta name="robots" content="noindex">', 1)
P = ('pizza/', 'development/')
with ThreadPoolExecutor(6) as ex:
    print('фото', sum(ex.map(put, [(p + i, (root / i).read_bytes(), 'image/webp', YEAR) for p in P for i in sorted(imgs)])))
for p in P:
    put((p + 'admin/render.js', (root / 'admin/render.js').read_bytes(), 'text/javascript; charset=utf-8', 'no-cache'))
    put((p + 'admin/index.html', (root / 'admin/index.html').read_bytes(), 'text/html; charset=utf-8', 'no-cache'))
    put((p + 'data/menu.json', (root / 'data/menu.json').read_bytes(), 'application/json; charset=utf-8', 'no-cache'))
    put((p + 'index.html', page if p == 'pizza/' else dev, 'text/html; charset=utf-8', 'no-cache'))
print('готово')
