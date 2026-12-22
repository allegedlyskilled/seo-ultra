# Next.js and Vercel

Read this when the site is a Next.js App Router app, or is deployed on Vercel. It covers the framework behaviours that change what a crawler receives. Dated 2026-11-28 against Next.js 16.4 (released 6 October 2026). Read the installed version's own docs (`node_modules/next/dist/docs/`) before you write code; they beat this file whenever the two disagree.

Each line says how it was checked: **checked** means the source page was opened on 2026-11-28; **report** means it comes from the seo-ultra research reports of 2026-11-28, which read their sources through a summarising tool.

## What a crawler gets from an App Router page

- **Metadata that can't be prerendered is streamed into `<body>`.** Since 15.2, when `generateMetadata` can't be prerendered, Next.js sends the page first and appends the tags to `<body>`. The exception is user agents on the `htmlLimitedBots` list, which get them in `<head>`. The default list covers Bingbot, Twitterbot, Slackbot and Google's hyphenated crawlers (AdsBot-Google and similar), but not plain Googlebot or any AI crawler. Setting `htmlLimitedBots` *replaces* the default list, so a short regex silently drops the social preview bots. (htmlLimitedBots page: checked. The `<body>` placement: report, plus a summary of the generate-metadata page, not read word for word.)
- **Google only accepts rel=canonical in `<head>`** (checked: https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls). A canonical streamed into `<body>` is therefore a real defect, whatever else Google tolerates there. The lint's `canonical-in-body` and `metadata-in-body` rules catch this in saved HTML.
- **The fix is to prerender the metadata.** Prerendered metadata sits in `<head>` for every client. Under Cache Components this means a known parameter list (`generateStaticParams`), cached data (`'use cache'`, `cacheLife`, `cacheTag`), and no `searchParams` in metadata. The 16.4 `ensureStatic` segment option fails the build if dynamic content enters a route. (report: nextjs.org/docs/app/getting-started/caching, nextjs.org/blog/next-16-4)
- **A late `notFound()` returns 200 with an injected noindex, not a 404.** A late `redirect()` becomes a client-side meta refresh. Under Cache Components the shell goes out first, so a request-time `notFound()` inside a page can never produce a 404. Decide status in `proxy.ts` (the v16 replacement for `middleware.ts`) before anything renders. (report: nextjs.org/docs/app/guides/streaming)
- **Streamed Suspense content arrives later, inside a hidden element plus a swap script.** Googlebot renders it. Parsers that run no scripts get the fallback first. Keep headings, body copy, internal links, prices, JSON-LD and the LCP image outside request-time Suspense boundaries. (report; the effect on AI extractors is untested)
- **HTML-limited bots skip the static shell and trigger a request-time render.** If that render needs data that's only available at build time, those bots get a 500 while people see a working page. (report: Next.js caching guide)
- **JSON-LD is a native `<script type="application/ld+json">` in the Server Component**, not `next/script`. Escape `<` as `\u003c`: `JSON.stringify(jsonLd).replace(/</g, '\\u003c')`. (report: nextjs.org/docs/app/guides/json-ld)
- **Metadata merges shallowly.** A canonical set in the root layout is inherited by every page that doesn't set `alternates`. A child that sets `openGraph` without images loses the parent's image. Set `metadataBase` once and the canonical per page, built from the pathname. (report: generate-metadata docs)
- **Use real links.** `<Link>` renders a real `<a href>`. Buttons with `onClick` navigation are invisible to crawlers.

## Status codes and redirects

- `redirects()` in `next.config.ts` runs before rendering. `permanent: true` returns a 308, which Google reads as permanent. A 307 is temporary for Google, and Bing tolerates temporary redirects for less than two days. Every permanent move must be an explicit 301 or 308. (report: Vercel and Google redirect docs)
- **A removed URL redirected to the homepage or an unrelated page is a soft 404** (checked: https://developers.google.com/search/docs/crawling-indexing/troubleshoot-crawling-errors). Redirect only to a true replacement; otherwise return 404 or 410.
- **Google documents 404 and 410 as the same for indexing** (checked, same page), though `learned.md` has a case for 410. Use 410 for records that existed and were removed on purpose, and 404 for URLs that never existed. A catch-all that returns 410 for every unknown slug blurs the two.
- **An unlisted dynamic param can answer 200 first and 404 or 308 afterwards.** On a local `next start` (16.4.6), a page whose unlisted param hit `notFound()` returned 200 with an injected noindex on the first request and a cached 404 after that. One that hit `permanentRedirect()` returned 200 with a meta refresh, then a cached 308 with **no `Location` header**, which no client can follow. Browser user agents got the 200 while HTML-limited bots got the real status. Not reproduced on Vercel, whose crawler handling may differ. So ask for every probe twice, from more than one user agent, and decide status and redirects in `proxy.ts` or `next.config.ts`, never in the page. `site_audit.py` does both. (report)
- If the site doesn't publish `llms.txt`, make sure that path returns a real 404. Catch-all routes often return a 200 HTML page there. (report: Common Crawl, July 2026)

## Vercel

- **Preview deployments get `X-Robots-Tag: noindex` automatically, but previews on a custom branch domain such as `staging.example.com` don't.** Add a `headers()` rule keyed on `VERCEL_ENV !== 'production'`. (report: Vercel KB)
- **The AI Bots managed ruleset has separate "AI Crawlers" and "AI Assistants" actions** (since 29 October 2026). The Assistants group contains OAI-SearchBot, PerplexityBot and Claude-SearchBot, so denying it removes the site from those engines' answers. The Crawlers group includes Applebot, which also powers Siri and Spotlight. Leave both in `log` and deny only by deliberate decision. (report: Vercel changelog and bot-management docs)
- **Bot Protection in challenge mode serves a JavaScript challenge**, which a client that runs no JavaScript can't pass. Roll it out in `log` mode first, add `bypass` rules for content paths, and protect forms and APIs with BotID instead. (report)
- Check the robots.txt that is actually served when a CDN such as Cloudflare sits in front. Managed AI rules were added to and removed from customers' files during 2026. (report)

## robots.ts and sitemaps

- Three kinds of bot per vendor: training (GPTBot, ClaudeBot, Google-Extended), search index (OAI-SearchBot, Claude-SearchBot, PerplexityBot; Google's AI features follow Googlebot), and user-triggered fetchers (ChatGPT-User, Claude-User, Perplexity-User), which may ignore robots.txt. Blocking a training bot doesn't remove the site from answers; blocking a search bot does. (report: OpenAI, Anthropic and Perplexity bot docs)
- **Google-Extended also controls grounding in the Gemini app**, not only training. A site that wants to be cited there should leave it allowed. It doesn't affect inclusion or ranking in Google Search. (checked: https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers)
- Leave `/_next/` crawlable, because Google doesn't render resources that robots.txt blocks. This is the lint's `robots-blocks-assets` rule. (Google JavaScript SEO basics)
- Over 50,000 URLs, split the sitemap with `generateSitemaps` and list each file in `robots.ts`'s `sitemap` array; the docs describe no automatic sitemap index. (report; verify in a build)

## How to check

- `next build`, then `next start`, and fetch each page template with curl as described in `rendered-check.md`. Use the Googlebot user agent (the streamed path), Bingbot (the HTML-limited path) and OAI-SearchBot (a non-rendering AI fetcher).
- Save each response under `checks/` so its folder path matches its URL (`/pricing/` becomes `pricing/index.html`), then run `seo_lint.py` on that folder.
- `curl -sI` a slug that doesn't exist and check for a 404 *status*, not a 200 page that says "not found".

## Outdated patterns

Tutorials written before v16 still dominate search results. In 16.4: `proxy.ts` instead of `middleware.ts`; `cacheComponents: true` instead of `experimental.ppr`/`dynamicIO`; awaited `params` and `searchParams`; `revalidateTag(tag, 'max')`; `cacheLife`/`cacheTag` without `unstable_`; `<Image preload>` instead of `priority`; `images.remotePatterns` instead of `domains`; `viewport` as its own export. `dynamicParams = false` isn't available with Cache Components, so guard unknown slugs in `proxy.ts`. (report: v16 upgrade guide)
