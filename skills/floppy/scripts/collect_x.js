// Paste into the page at https://x.com/i/bookmarks (Bookmarks tab open). Read-only: it scrolls and opens "Show more".
// Set window.__bmStop first to the IDs in last-top.json for an incremental run, or leave it unset for a full run.
// Poll window.__bmReport() until done is true, then run window.__bmSave() (or __bmNew and __bmPage for small syncs).
window.__bm = new Map();
window.__bmState = { running: true, done: false, steps: 0, idle: 0, errors: 0, noId: 0, gaps: 0, why: '' };
window.__bmTop = () => [...document.querySelectorAll('article')].filter(a => !a.parentElement.closest('article'));
window.__bmMore = a => [...a.querySelectorAll('button')].filter(b => /^show more$/i.test(b.innerText.trim()));
window.__bmLink = a => [...a.querySelectorAll('a[href*="/status/"]')].find(x =>
  x.closest('article') === a && /^\/[^/]+\/status\/\d+$/.test(x.getAttribute('href')) && x.innerText.trim());
window.__bmGrab = () => {
  let added = 0;
  for (const a of window.__bmTop()) {
    try {
      const l = window.__bmLink(a);
      if (!l) { window.__bmState.noId++; continue; }
      const [, author, id] = l.getAttribute('href').match(/^\/([^/]+)\/status\/(\d+)/);
      const inner = [...a.querySelectorAll('article')];           // quoted posts are nested articles
      const own = e => !inner.some(q => q.contains(e));
      const dirs = [...a.querySelectorAll('[dir=auto]')].filter(own);
      const rec = {
        id, author, posted: l.innerText.trim(), name: dirs[0] ? dirs[0].innerText : '',
        text: dirs.filter(e => e.tagName !== 'BUTTON' && !e.closest('a,[role=link]')).map(e => e.innerText).join('\n'),
        quoted: inner.map(q => q.innerText).join('\n---\n'), raw: a.innerText,
        video: [...a.querySelectorAll('video')].filter(own).length > 0,
        images: [...a.querySelectorAll('img')].filter(i => own(i) && /\/media\//.test(i.src)).length,
        truncated: window.__bmMore(a).length > 0
      };
      // X keeps article text outside the post text, so take it from the whole post, minus any quoted post.
      const mine = inner.reduce((t, q) => t.replace(q.innerText, ''), a.innerText);
      rec.article = (mine.split('\nArticle\n')[1] || '').slice(0, 600);
      const old = window.__bm.get(id);
      if (!old) { rec.order = window.__bm.size + 1; window.__bm.set(id, rec); added++; }
      else if (rec.raw.length > old.raw.length + 5) { rec.order = old.order; window.__bm.set(id, rec); }
    } catch (e) { window.__bmState.errors++; }
  }
  return added;
};
window.__bmReport = () => {
  const v = [...window.__bm.values()];
  return JSON.stringify({ ...window.__bmState, posts: v.length, truncated: v.filter(x => x.truncated).length,
    oldest: v.length ? v[v.length - 1].posted : '' });
};
// For small syncs, read new posts from the page instead of downloading. A tool result cuts any string at 1,000 characters,
// so the posts come out as short pieces of one JSON text. Save the pieces unchanged as a JSON array: merge joins and checks them.
window.__bmPieces = () => {
  const seen = new Set(window.__bmStop || []), cut = (t, n) => [...t].slice(0, n).join('');
  const posts = [...window.__bm.values()].filter(x => !seen.has(x.id)).map(r => {
    const text = cut(r.text, 1500);
    return { id: r.id, author: r.author, text, chars: [...text].length, quoted: cut(r.quoted, 500), article: r.article,
      video: r.video, images: r.images, order: r.order };
  });
  const all = [...JSON.stringify(posts)], out = [];
  for (let i = 0; i < all.length; i += 800) out.push(all.slice(i, i + 800).join(''));
  return { posts: posts.length, out };
};
window.__bmNew = () => { const p = window.__bmPieces(); return `${p.posts} new, ${Math.ceil(p.out.length / 10)} pages`; };
window.__bmPage = (k = 0) => window.__bmPieces().out.slice(k * 10, k * 10 + 10);
window.__bmSave = () => {
  const u = URL.createObjectURL(new Blob([JSON.stringify([...window.__bm.values()])], { type: 'application/json' }));
  const d = document.createElement('a');
  d.href = u; d.download = 'x-bookmarks-raw.json';
  document.body.appendChild(d); d.click(); d.remove();
  return window.__bm.size + ' posts sent to downloads';
};
(async () => {
  const S = window.__bmState, wait = ms => new Promise(r => setTimeout(r, ms));
  const stop = new Set(window.__bmStop || []), need = Math.min(10, stop.size);
  const end = why => { S.done = true; S.running = false; S.why = why; };
  window.scrollTo(0, 0); await wait(4000);
  while (S.running) {
    let added = window.__bmGrab();
    const more = window.__bmTop().flatMap(window.__bmMore);
    more.forEach(b => b.click());
    if (more.length) await wait(500);
    added += window.__bmGrab();
    if (need && [...stop].filter(i => window.__bm.has(i)).length >= need) { end('reached bookmarks from last time'); break; }
    const arts = window.__bmTop(), last = arts[arts.length - 1];
    let moved = false;
    if (last) {
      // Move to the last loaded post and go on only once newer ones render below it. Fixed-distance scrolling skips posts.
      const id = (window.__bmLink(last) || last).getAttribute('href');
      last.scrollIntoView({ block: 'start' });
      for (let i = 0; i < 12 && !moved; i++) {
        await wait(250);
        const ids = window.__bmTop().map(a => (window.__bmLink(a) || a).getAttribute('href')), k = ids.indexOf(id);
        if (k >= 0 && k < ids.length - 1) moved = true;
        else if (k < 0 && ids.length && i > 6) { S.gaps++; moved = true; }
      }
    }
    S.steps++;
    if (moved || added) S.idle = 0;
    else { S.idle++; window.scrollTo(0, document.documentElement.scrollHeight); await wait(2000); }
    if (S.idle >= 15) end('end of list');
  }
})();
'started';
