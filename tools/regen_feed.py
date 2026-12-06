# Перегенерация ленты в index.html из data/menu.json тем же генератором, что у админки (admin/render.js)
import pathlib,json,sys
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent.parent
menu=json.load(open(root/'data/menu.json',encoding='utf-8'))
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.set_content('<html></html>')
    pg.add_script_tag(content=(root/'admin/render.js').read_text(encoding='utf-8'))
    feed=pg.evaluate("m=>MenuRender.feedHTML(m.items,'')",menu); b.close()
s=(root/'index.html').read_text(encoding='utf-8')
i=s.index('<!--FEED-->')+len('<!--FEED-->'); j=s.index('<!--/FEED-->')
(root/'index.html').write_text(s[:i]+'\n'+feed+'\n'+s[j:],encoding='utf-8',newline='')
print('ok',feed.count('<figure'))
