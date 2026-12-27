# Облачная функция админки меню «Издательства пиццы».
# Пишет в бакет izdatelstvo.rest: data/menu.json (+ копия в data/history/), фото в img/feed/,
# и вклеивает ленту между <!--FEED--> и <!--/FEED--> в index.html. Ключи облака в браузер не попадают:
# функция работает от сервисного аккаунта (IAM-токен из context), доступ к ней — по паролю ADMIN_PASSWORD.
import base64, hmac, json, os, re, time, urllib.parse, urllib.request, urllib.error
from xml.etree import ElementTree as ET

BUCKET = 'https://storage.yandexcloud.net/izdatelstvo.rest/'
# куда разрешено публиковать → куда продублировать (development/ — черновая копия сайта, не должна отставать)
PREFIXES = {'pizza/': ['development/'], 'development/': []}
IMG_RE = re.compile(r'^img/feed/[a-z0-9][a-z0-9-]{0,80}\.webp$')


def s3(method, key, token, data=None, ctype=None, cache=None, query=''):
    url = BUCKET + urllib.parse.quote(key) + query
    h = {'X-YaCloud-SubjectToken': token}
    if ctype: h['Content-Type'] = ctype
    if cache: h['Cache-Control'] = cache
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def resp(code, obj):
    return {'statusCode': code, 'headers': {'Content-Type': 'application/json; charset=utf-8',
            'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Content-Type',
            'Access-Control-Allow-Methods': 'POST, OPTIONS'},
            'body': json.dumps(obj, ensure_ascii=False)}


def splice(page, feed):
    page = page.decode('utf-8')
    i, j = page.find('<!--FEED-->'), page.find('<!--/FEED-->')
    if i < 0 or j < i:
        return None
    return (page[:i + len('<!--FEED-->')] + '\n' + feed + '\n' + page[j:]).encode('utf-8')


def write(pre, tok, menu, page):
    a, _ = s3('PUT', pre + 'data/menu.json', tok, menu, 'application/json; charset=utf-8', 'no-cache')
    b, _ = s3('PUT', pre + 'index.html', tok, page, 'text/html; charset=utf-8', 'no-cache')
    return a, b


def handler(event, context):
    if event.get('httpMethod') == 'OPTIONS':
        return resp(204, {})
    body = event.get('body') or ''
    if event.get('isBase64Encoded'):
        body = base64.b64decode(body).decode('utf-8')
    try:
        d = json.loads(body)
    except Exception:
        return resp(400, {'error': 'bad json'})
    if not hmac.compare_digest(str(d.get('password', '')).encode(), os.environ['ADMIN_PASSWORD'].encode()):
        time.sleep(1.5)
        return resp(403, {'error': 'Неверный пароль'})
    tok = context.token['access_token']
    pre = d.get('prefix', 'development/')
    if pre not in PREFIXES:
        return resp(400, {'error': 'prefix'})
    act = d.get('action')

    if act == 'ping':
        return resp(200, {'ok': True})

    # фото шлются по одному до сохранения меню: у запроса к функции предел 3,5 МБ
    if act == 'photo':
        key = str(d.get('key', ''))
        if not IMG_RE.match(key):
            return resp(400, {'error': 'имя фото: ' + key})
        raw = base64.b64decode(d.get('b64', ''))
        if len(raw) > 2_500_000 or raw[:4] != b'RIFF':
            return resp(400, {'error': 'фото не webp: ' + key})
        for p in [pre] + PREFIXES[pre]:
            c, _ = s3('PUT', p + key, tok, raw, 'image/webp', 'public, max-age=31536000')
            if c != 200:
                return resp(502, {'error': 'фото %s: %s' % (key, c)})
        return resp(200, {'ok': True})

    if act == 'history':
        q = '?list-type=2&prefix=' + urllib.parse.quote(pre + 'data/history/')
        code, raw = s3('GET', '', tok, query=q)
        if code != 200:
            return resp(502, {'error': 'list %s' % code})
        ns = {'s': 'http://s3.amazonaws.com/doc/2006-03-01/'}
        keys = [k.text for k in ET.fromstring(raw).iter('{%s}Key' % ns['s'])]
        keys = sorted((k[len(pre):] for k in keys if k.endswith('.json')), reverse=True)[:40]
        return resp(200, {'items': keys})

    if act == 'save':
        menu, feed = d.get('menu'), d.get('feed', '')
        if not isinstance(menu, dict) or not isinstance(menu.get('items'), list) or not menu['items']:
            return resp(400, {'error': 'пустое меню'})
        if '<figure' not in feed or '<!--' in feed or '<script' in feed.lower() or len(feed) > 1_500_000:
            return resp(400, {'error': 'лента не прошла проверку'})
        # 1) лента в index.html — сначала собираем, пишем только если всё цело
        c, page = s3('GET', pre + 'index.html', tok)
        if c != 200:
            return resp(502, {'error': 'index.html: %s' % c})
        page = splice(page, feed)
        if page is None:
            return resp(500, {'error': 'нет меток ленты в index.html'})
        # 2) копия прошлой версии меню
        c, old = s3('GET', pre + 'data/menu.json', tok)
        stamp = time.strftime('%Y-%m-%d_%H-%M-%S', time.gmtime(time.time() + 3 * 3600))
        if c == 200:
            s3('PUT', pre + 'data/history/menu-%s.json' % stamp, tok, old, 'application/json; charset=utf-8', 'no-cache')
        # 3) запись
        menu['saved'] = stamp
        raw = json.dumps(menu, ensure_ascii=False, indent=1).encode('utf-8')
        c1, c2 = write(pre, tok, raw, page)
        if c1 != 200 or c2 != 200:
            return resp(502, {'error': 'запись: %s/%s' % (c1, c2)})
        # 4) черновая копия: её сбой публикацию не отменяет
        mirror = True
        for p in PREFIXES[pre]:
            c, pg = s3('GET', p + 'index.html', tok)
            pg = splice(pg, feed) if c == 200 else None
            mirror = mirror and pg is not None and write(p, tok, raw, pg) == (200, 200)
        return resp(200, {'ok': True, 'saved': stamp, 'mirror': mirror})

    return resp(400, {'error': 'action'})
