# Middleware: serve R2 media and deduped copies at their old URLs

Cloudflare Pages Functions, `functions/_middleware.js`. It runs on every request when there is no
`_routes.json`, so serving from here adds no Function invocations a site with middleware doesn't already pay.
Bind the bucket in Pages > Settings > Bindings (e.g. `MEDIA`), **for Production and Preview both**.

Every rule below is a production incident, not a nicety:

| Rule | What broke without it |
|---|---|
| Answer `Range` with **206** + `Content-Range` | Safari won't play `<audio>`/`<video>` that answers a range with 200. |
| `env.ASSETS.fetch` **ignores Range**, so slice it yourself (`withRange`) | Deduped videos came back 200 on seek, while static files on the custom domain got 206 from the edge. |
| On an R2 miss for anything `_redirects` may move, **return null** (fall through to `next()`) | Old URLs of renamed deck PDFs answered 404 instead of their 301. Keep a hard 404 only for audio: an `<audio>` element fails silently on an HTML fallback. |
| Read unused range keys by **value**, not `in` | Real R2 returns `{offset, length, suffix: undefined}`, so `'suffix' in r` was true and the response said "bytes NaN-NaN/…". |
| Serve dedupe copies **before** host branches that pass assets to `next()` | A dashboard subdomain that sent assets straight to `next()` would 404 every dropped copy. |
| Rewrite, never redirect | Relative URLs inside a copied folder (a Learn lesson's `lib/`, a sim's assets) must resolve against the URL that was asked for. |
| Functions that call `env.ASSETS.fetch(path)` **bypass the middleware** | Never dedupe or move those paths: HTML, JSON the Functions read, root files. |

```js
// ---- R2 media at their old URLs ------------------------------------------------------------
// One regex = the URL form of the build step's strip PATTERN; keep the two in sync with a test
// (every manifest key must match both).
export const MEDIA_PATH = /^\/(?:[^/]+\/[^/]+\/audio\/[^/]+\/[^/]+\.mp3|[^/]+\/[^/]+\/decks\/[^/]+\.(?:pdf|pptx)|images\/[^/]+\.mp4)$/;
const TYPES = { mp3: 'audio/mpeg', mp4: 'video/mp4', pdf: 'application/pdf',
  pptx: 'application/vnd.openxmlformats-officedocument.presentationml.presentation' };

export async function serveMedia(request, env) {
  const url = new URL(request.url);
  if (!MEDIA_PATH.test(url.pathname) || !env || !env.MEDIA) return null;
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Method Not Allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
  }
  let key;
  try { key = decodeURIComponent(url.pathname.slice(1)); } catch { return new Response('Not Found', { status: 404 }); }
  const ranged = request.method === 'GET' && request.headers.has('range');
  const obj = request.method === 'HEAD'
    ? await env.MEDIA.head(key)
    : await env.MEDIA.get(key, { range: request.headers, onlyIf: request.headers });
  if (!obj) {
    if (!key.endsWith('.mp3')) return null;   // let docs/_redirects move a renamed export or video
    return new Response('Not Found', { status: 404, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  }
  const headers = new Headers();
  if (typeof obj.writeHttpMetadata === 'function') obj.writeHttpMetadata(headers);
  headers.set('Content-Type', TYPES[key.slice(key.lastIndexOf('.') + 1)] || 'application/octet-stream');
  headers.set('ETag', obj.httpEtag);
  headers.set('Accept-Ranges', 'bytes');
  if (!headers.has('Cache-Control')) headers.set('Cache-Control', 'public, max-age=86400');
  if (request.method === 'HEAD') { headers.set('Content-Length', String(obj.size)); return new Response(null, { status: 200, headers }); }
  if (!('body' in obj) || obj.body == null) return new Response(null, { status: 304, headers });   // onlyIf not met
  const r = obj.range;
  if (ranged && r) {
    const suffix = typeof r.suffix === 'number';                       // by VALUE: unused keys are undefined
    const offset = suffix ? obj.size - r.suffix : (r.offset ?? 0);
    const length = suffix ? r.suffix : (r.length ?? obj.size - offset);
    headers.set('Content-Range', `bytes ${offset}-${offset + length - 1}/${obj.size}`);
    headers.set('Content-Length', String(length));
    return new Response(obj.body, { status: 206, headers });
  }
  headers.set('Content-Length', String(obj.size));
  return new Response(obj.body, { status: 200, headers });
}

// ---- byte-identical copies, uploaded once (scripts/pages_dedupe.py) -------------------------
export const DEDUPE_MAP_PATH = '/_shared/dedupe-map.json';
export const DEDUPE_EXT = /\.(?:js|mjs|css|json|woff2?|ttf|otf|mp4|webm|png|jpe?g|gif|svg|webp|txt|csv|map)$/i;  // = pages_dedupe.EXTS
let dedupeMap = null;
export function _resetDedupeMap() { dedupeMap = null; }   // tests

function loadDedupeMap(env, origin) {
  if (!dedupeMap) {
    dedupeMap = env.ASSETS.fetch(new Request(new URL(DEDUPE_MAP_PATH, origin)))
      .then((res) => (res.ok ? res.json() : {})).catch(() => ({}))
      .then((obj) => new Map(Object.entries(obj || {})));
  }
  return dedupeMap;                                           // once per isolate; never for an HTML request
}

export async function serveDuplicate(request, env) {
  const url = new URL(request.url);
  if (!env || !env.ASSETS || !DEDUPE_EXT.test(url.pathname)) return null;
  if (request.method !== 'GET' && request.method !== 'HEAD') return null;
  let path;
  try { path = decodeURIComponent(url.pathname); } catch { return null; }
  const kept = (await loadDedupeMap(env, url.origin)).get(path);
  if (!kept) return null;
  const target = new URL(kept, url.origin);
  target.search = url.search;
  return withRange(request, await env.ASSETS.fetch(new Request(target, request)));
}

// env.ASSETS answers a Range request with the whole file: slice one byte range into a 206 here.
export async function withRange(request, res) {
  const range = request.method === 'GET' ? request.headers.get('range') : null;
  const headers = new Headers(res.headers);
  headers.set('Accept-Ranges', 'bytes');
  if (!range || res.status !== 200) return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
  const buf = new Uint8Array(await res.arrayBuffer());
  const size = buf.length;
  let start, end;
  if (m && m[1] !== '') { start = Number(m[1]); end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1); }
  else if (m && m[2] !== '') { start = Math.max(size - Number(m[2]), 0); end = size - 1; }
  if (!m) { headers.set('Content-Length', String(size)); return new Response(buf, { status: 200, headers }); }  // multipart: whole file
  if (start === undefined || start > end || start >= size) {
    headers.set('Content-Range', `bytes */${size}`); headers.delete('Content-Length');
    return new Response(null, { status: 416, headers });
  }
  headers.set('Content-Range', `bytes ${start}-${end}/${size}`);
  headers.set('Content-Length', String(end - start + 1));
  return new Response(buf.slice(start, end + 1), { status: 206, headers });
}

// ---- in onRequest, BEFORE any host-specific branch that calls next() for assets ------------
//   const dup = await serveDuplicate(request, context.env); if (dup) return dup;
//   const media = await serveMedia(request, context.env);   if (media) return media;
```

## Tests to copy (node --test, no network)

- Fake R2 binding: `get(k, {range, onlyIf})` returning `{size, httpEtag, writeHttpMetadata, range, body}` with
  unused range keys set to `undefined` (the real shape), `head(k)`.
- Fake `env.ASSETS.fetch` that **ignores Range** (returns 200 with the whole body), like the real one.
- Assert: 200 / 206 + `Content-Range` (explicit, open-ended, suffix) / 304 / 416 / 405; content type by extension;
  an R2 miss on a non-audio path returns `null`; the dedupe map is fetched once and never for `.html` or
  extensionless paths; no map means `null`; `DEDUPE_EXT` matches exactly the dedupe script's `EXTS`
  (parse the Python file in the test); `MEDIA_PATH` matches every manifest key and none of a list of near-misses.
- A test that FAILS on the old middleware for every behaviour you add, and say so in the commit.
