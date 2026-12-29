// Run in the page at https://www.instagram.com/USERNAME/saved/ (the page that shows the folders). Reads only.
// It asks Instagram for the same saved-posts list the page itself loads, one page at a time, and stops at the first refusal.
// Set window.__igStop first to the IDs in last-top-instagram.json for a sync, or leave it unset for a full run.
// Poll window.__igReport() until done is true, then window.__igSave() (or __igNew and __igPage for small syncs).
window.__ig = new Map();
window.__igFolders = window.__igFolders || {};
window.__igState = { running: true, done: false, pages: 0, skipped: 0, why: '' };
window.__igReadFolders = () => {
  for (const a of document.querySelectorAll('a[href*="/saved/"]')) {
    const m = a.getAttribute('href').match(/\/saved\/([^/]+)\/(\d+)\/?$/);
    if (m) window.__igFolders[m[2]] = a.innerText.trim().split('\n')[0].trim() || m[1].replace(/-/g, ' ');
  }
};
window.__igPosts = () => [...window.__ig.values()].map(({ folderIds, ...p }) => {
  const collections = folderIds.map(i => window.__igFolders[i]).filter(Boolean).map(n => n.replace(/,/g, ' '));
  return collections.length ? { ...p, collections } : p;
});
window.__igReport = () => {
  const v = [...window.__ig.values()], unnamed = new Set(v.flatMap(p => p.folderIds).filter(i => !window.__igFolders[i]));
  return JSON.stringify({ ...window.__igState, posts: v.length, folders: Object.keys(window.__igFolders).length,
    unnamedFolders: [...unnamed].map(i => 'id ' + i), oldest: v.length ? v[v.length - 1].date : '' });
};
// Small syncs: short pieces of one JSON text, because a tool result cuts long strings. merge joins and checks them.
window.__igPieces = () => {
  const seen = new Set(window.__igStop || []);
  const posts = window.__igPosts().filter(p => !seen.has(p.id)).map(p => ({ ...p, chars: [...p.text].length }));
  const all = [...JSON.stringify(posts)], out = [];
  for (let i = 0; i < all.length; i += 800) out.push(all.slice(i, i + 800).join(''));
  return { posts: posts.length, out };
};
window.__igNew = () => { const p = window.__igPieces(); return `${p.posts} new, ${Math.ceil(p.out.length / 10)} pages`; };
window.__igPage = (k = 0) => window.__igPieces().out.slice(k * 10, k * 10 + 10);
window.__igSave = () => {
  const d = document.createElement('a');
  d.href = URL.createObjectURL(new Blob([JSON.stringify(window.__igPosts())], { type: 'application/json' }));
  d.download = 'instagram-saved-raw.json';
  document.body.appendChild(d); d.click(); d.remove();
  return window.__ig.size + ' posts sent to downloads';
};
(async () => {
  const S = window.__igState, wait = ms => new Promise(r => setTimeout(r, ms));
  const stop = new Set(window.__igStop || []), need = Math.min(10, stop.size);
  const end = why => { S.done = true; S.running = false; S.why = why; };
  for (let i = 0, last = -1; i < 60; i++) { // folders load as the page scrolls
    window.__igReadFolders();
    const n = Object.keys(window.__igFolders).length;
    if (n === last && i > 3) break;
    last = n;
    window.scrollTo(0, document.documentElement.scrollHeight);
    await wait(1000);
  }
  let next = '';
  while (S.running) {
    let data;
    try {
      const res = await fetch('/api/v1/feed/saved/posts/' + (next ? '?max_id=' + encodeURIComponent(next) : ''),
        { headers: { 'x-ig-app-id': '936619743392459', 'x-requested-with': 'XMLHttpRequest' } }); // the public ID of Instagram's own website
      if (!res.ok) { end(`Instagram refused (${res.status}), stopped`); break; }
      data = await res.json();
    } catch (e) { end('stopped: ' + e.message); break; }
    if (!Array.isArray(data.items)) { end('stopped: Instagram changed its answer'); break; }
    for (const { media: m } of data.items) {
      if (!m || !m.code || !m.user || !m.user.username) { S.skipped++; continue; } // deleted or hidden account
      if (window.__ig.has(m.code)) continue;
      const video = m.media_type === 2;
      window.__ig.set(m.code, {
        source: 'Instagram', id: m.code, author: m.user.username,
        link: `https://www.instagram.com/${m.product_type === 'clips' ? 'reel' : 'p'}/${m.code}/`,
        text: [...((m.caption && m.caption.text) || '')].slice(0, 1500).join(''),
        date: new Date(m.taken_at * 1000).toISOString().slice(0, 10),
        video, images: video ? 0 : m.carousel_media_count || 1,
        order: window.__ig.size, folderIds: (m.saved_collection_ids || []).map(String),
      });
    }
    S.pages++;
    if (need && [...stop].filter(i => window.__ig.has(i)).length >= need) { end('reached saved posts from last time'); break; }
    if (!data.more_available || !data.next_max_id) { end('end of list'); break; }
    if (data.next_max_id === next) { end('stopped: Instagram repeated a page'); break; }
    next = data.next_max_id;
    await wait(1500 + Math.random() * 1000); // slow on purpose
  }
})();
'started';
