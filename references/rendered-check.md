# Served HTML against the rendered page

A crawler's first look, link previews (Slack, X, iMessage, LinkedIn) and many AI crawlers read the HTML as served and run no scripts. Google renders later, sometimes much later. So check both, and compare.

## 1. Serve it

Serve the folder the production server would serve: the build output for a framework (`dist`, `out`, `build`, `.output/public`), or the folder of plain HTML.

```
python3 -m http.server --bind 127.0.0.1 8765 --directory <site folder>
```

For a framework that renders on the server (Next.js, Nuxt, SvelteKit, Astro SSR), run its production server instead (`next build && next start`, and so on). The dev server's HTML often differs from production's.

## 2. The served HTML

```
mkdir -p checks
curl -s -o checks/served-<page>.html -w '%{http_code} %{content_type}\n' http://127.0.0.1:8765/<path>
curl -sI http://127.0.0.1:8765/<path> | grep -i '^x-robots-tag'
python3 <skill-dir>/scripts/seo_lint.py <site folder> --json > checks/seo-lint.json
```

The `X-Robots-Tag` header does what a robots meta tag does, but the lint can't see it because it only reads files. Check it on the production server or host (Vercel, Netlify and Cloudflare preview deployments often send `noindex` there), not only locally.

**Security headers.** While you have the headers, look for the three that audit tools report:

```
curl -sI <url> | grep -iE '^(content-security-policy|x-content-type-options|x-frame-options)'
```

- `X-Content-Type-Options: nosniff` and framing protection (`frame-ancestors` in the CSP, or `X-Frame-Options`) are safe on most sites. Ask first if other sites embed the page.
- A full CSP can break scripts, so start it as `Content-Security-Policy-Report-Only`, load the deployed page, and enforce it once the console is clean. `frame-ancestors` does nothing in a report-only policy, so send it in an enforced one.
- Set them where the host or framework sets headers (`headers()` in `next.config`, `vercel.json`, a `_headers` file). A static server on your machine won't send them, so only the deployed URL settles it.

Report a missing one as security hygiene, never as something that affects ranking. Add headers only when the user asked for them or for the audit's findings to be fixed.

For a server-rendered app with no static folder, save each page's served HTML into a scratch folder that matches its URL path (`/pricing/` goes to `pricing/index.html`), copy `robots.txt` and `sitemap.xml` next to them, and lint that folder.

**Fetch as more than one client.** Frameworks serve different HTML to different user agents. Next.js streams metadata into `<body>` for Googlebot and AI crawlers, and sends it in `<head>` to the bots on its `htmlLimitedBots` list. Save one copy per agent and lint each:

```
for ua in "Googlebot/2.1 (+http://www.google.com/bot.html)" "bingbot/2.0" "OAI-SearchBot/1.0" "curl/8"; do
  name=$(echo "$ua" | cut -d/ -f1); mkdir -p "checks/$name"
  curl -s -A "Mozilla/5.0 (compatible; $ua)" -o "checks/$name/index.html" http://127.0.0.1:8765/<path>
done
python3 <skill-dir>/scripts/seo_lint.py checks/Googlebot
```

`canonical-in-body` or `metadata-in-body` on the Googlebot copy but not the bingbot one is the streaming-metadata pattern (see `nextjs.md`). A copy that's missing the main text is what an AI fetcher sees.

Check the status codes separately: a missing page must return 404, not 200 with "Not found" text (`curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/definitely-missing`). Do it once per dynamic route too (`/events/definitely-missing`, `/products/definitely-missing`), since a catch-all often answers 200, or 410 for everything. For each redirect, `curl -sI` the old URL: it should be one hop, a 301 or 308 (not 302 or 307) for a permanent move, and it should land on an equivalent page, not the homepage, which Google treats as a soft 404.

## 3. The rendered page

Open the same URL in the session's browser tool (Claude in Chrome, Playwright MCP or Chrome DevTools MCP) and run this through its evaluate or JavaScript call once the page has settled:

```js
(() => {
  const q = s => [...document.querySelectorAll(s)];
  const meta = n => q(`meta[name="${n}"], meta[property="${n}"]`).map(m => m.content);
  const ld = q('script[type="application/ld+json"]').map(s => { try { const d = JSON.parse(s.textContent); return [].concat(d['@graph'] || d).map(x => x['@type']); } catch (e) { return 'INVALID'; } });
  return {
    url: location.href,
    title: document.title,
    description: meta('description'),
    robots: meta('robots').concat(meta('googlebot')),
    canonical: q('link[rel="canonical"]').map(l => l.href),
    h1: q('h1').map(h => h.textContent.trim().slice(0, 80)),
    lang: document.documentElement.lang,
    words: document.body.innerText.split(/\s+/).filter(Boolean).length,
    ogImage: meta('og:image'),
    jsonld: ld.flat(),
    links: q('a[href]').length,
    imgsNoAlt: q('img:not([alt])').length,
    renderBlocking: performance.getEntriesByType('resource').filter(r => r.renderBlockingStatus === 'blocking').map(r => r.name),
  };
})()
```

`renderBlocking` lists the files the browser waited for before the first paint. Only Chromium fills it in; in other browsers an empty list means nothing. For a script, add `defer` or `async`. For a font stylesheet, self-host the font with `font-display: swap`. A small site stylesheet can be inlined, but one that many pages share is often better left cached. One small stylesheet is normal, so report it as a finding only when it's large, third-party, or the user asked about it.

**Phone copy.** Google indexes the phone version. Fetch the page with a phone user agent and compare it with the desktop copy:

```
curl -s -A "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/140.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)" -o checks/phone.html <url>
```

If the HTML is the same, the content and metadata are too. If it differs, or phones are sent to another URL, compare the title, description, robots, canonical, H1, links, word count and JSON-LD. Then open the page at a phone width and run the snippet again: a script that removes content on small screens only shows up there.

**Lab speed.** In the same browser, on a fresh load:

```js
new Promise(done => {
  const v = { lcp: 0, cls: 0 };
  new PerformanceObserver(l => l.getEntries().forEach(e => { v.lcp = Math.round(e.startTime); })).observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) v.cls += e.value; })).observe({ type: 'layout-shift', buffered: true });
  setTimeout(() => done(v), 1000);
})
```

`lcp` is in milliseconds. Good is under 2,500 for `lcp` and under 0.1 for `cls`. Say it's one lab load on this machine's connection, never what visitors get. INP needs real interactions, so report it as unknown. Only Chromium supports all of this.

## 4. Compare

Write down both results side by side, per page:

| Field | Served | Rendered | Matters because |
|---|---|---|---|
| title, description | | | link previews and AI crawlers read the served one |
| robots | | | a served noindex wins, even if script removes it |
| canonical | | | they must match, or the served one must be absent |
| h1, words | | | a served page with a few words is blank to anything that doesn't render |
| og:image | | | previews never render scripts |
| JSON-LD types | | | markup added only by script is picked up later, if at all |

Any served-vs-rendered difference in robots or canonical is a P0. A served page that is a blank shell while the rendered page has the content is a P1 unless SEO.md says the page doesn't need search (an app behind a login).

## 5. Save the evidence

Save the lint's JSON and the browser result next to the work (for example `checks/seo-lint.json`, `checks/rendered-<page>.json`) so the hand-back's claims can be checked without rerunning anything.
