/* Генератор карточек ленты из data/menu.json — один для админки и для проверок.
   Порядок в items = порядок групп: promo → spec (строго по порядку) → top → normal (раскладка сама) → bottom → archive. */
(function (root) {
  const GROUPS = ['promo', 'spec', 'top', 'normal', 'bottom', 'archive'];
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const PIN = '<span class="pinned" role="img" aria-label="Закреплено"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><path d="M9 3h6l-1 6 3.5 3.5v1.5H6.5v-1.5L10 9 9 3Z"/><path d="M12 14v7"/></svg></span>';

  function sortItems(items) {
    return GROUPS.flatMap(g => items.filter(x => x.status === g));
  }

  function cardHTML(it, n, ord, base) {
    const a = [], add = (k, v) => { if (v !== '' && v != null && v !== false) a.push(`${k}="${esc(v)}"`); };
    const st = it.status;
    a.push(`class="fc${st === 'promo' ? ' promo' : ''}"`);
    if (st === 'top') add('data-top', '1');
    add('data-kind', it.kind);
    add('data-sim', it.sim);
    add('data-tone', it.tone || 'light');
    if (it.lst) add('data-lst', '1');
    if (st === 'bottom' || st === 'archive') add('data-end', '1');
    add('data-lpr', it.lst ? it.lpr : '');
    add('data-pr', it.pr);
    add('data-vol', it.vol); add('data-vol-en', it.vol_en);
    add('data-kbv', it.kbv); add('data-kbv-en', it.kbv_en);
    if (st === 'spec') { add('data-spec', '1'); add('data-ord', ord); }
    a.push('tabindex="0" role="button"');
    add('data-nm', it.nm); add('data-nm-en', it.nm_en);
    add('data-msg', it.msg); add('data-msg-en', it.msg_en);
    add('data-src', it.src); add('data-src-en', it.src_en);
    add('data-ing', it.ing); add('data-ing-en', it.ing_en);
    add('data-kbju', it.kbju);
    let tag = '';
    if (st === 'promo' || st === 'spec') tag = '<span class="tag" aria-hidden="true"><i data-w="спешл" data-w-en="special">!</i></span>';
    else if (st === 'archive') tag = '<span class="tag" aria-hidden="true"><i class="w" data-w="архив" data-w-en="archive" data-en="archive">архив</i></span>';
    else if (st === 'bottom' && it.tagw) tag = `<span class="tag" aria-hidden="true"><i class="w" data-w="${esc(it.tagw)}" data-w-en="${esc(it.tagw_en || it.tagw)}" data-en="${esc(it.tagw_en || it.tagw)}">${esc(it.tagw)}</i></span>`;
    if (tag && st !== 'promo' && st !== 'spec') add('data-tg', '1');
    if (st === 'archive') add('data-arch', '1');
    a.push(`style="--ar:${it.ar || (it.w + '/' + it.h)};--pin:${it.pin || '3/4'}"`);
    const src = (base || '') + it.img + (it.v ? '?v=' + it.v : '');
    /* sm — есть лёгкая копия 640 px (имя-640.webp): её берёт сетка, крупное фото остаётся для карточки */
    const set = it.sm ? ` srcset="${esc((base || '') + it.img.replace(/\.webp$/, '-640.webp') + (it.v ? '?v=' + it.v : ''))} 640w, ${esc(src)} ${it.w}w" sizes="(max-width:820px) 50vw, 25vw"` : '';
    const img = `<img src="${esc(src)}"${set} width="${it.w}" height="${it.h}" loading="lazy" alt="${esc(it.alt || it.nm)}">`;
    const cap = `<figcaption class="cap" data-n="${String(n).padStart(2, '0')}"${it.nm_en ? ` data-en="${esc(it.nm_en)}"` : ''}>${esc(it.nm)}</figcaption>`;
    return `<figure ${a.join(' ')}><div class="im">${img}${st === 'promo' ? PIN : ''}${tag}</div>${cap}</figure>`;
  }

  function feedHTML(items, base) {
    const list = sortItems(items);
    let ord = 0;
    return list.map((it, i) => '      ' + cardHTML(it, i + 1, it.status === 'spec' ? ++ord : 0, base)).join('\n');
  }

  root.MenuRender = { GROUPS, sortItems, cardHTML, feedHTML, esc };
})(typeof window !== 'undefined' ? window : globalThis);
