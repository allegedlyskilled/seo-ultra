# Metadata, previews and sitemaps

What goes in `<head>`, what link previews read, and how to build a sitemap a search engine trusts. Checked against the cited pages on 2026-11-28 unless a line says otherwise. Write these through the site's own metadata system (Next.js `metadata`/`generateMetadata`, Nuxt `useHead`, an Astro layout), never as a second set of hand-written tags next to it, and check the result in the served HTML (`rendered-check.md`), because frameworks merge, override and stream these tags.

## The head, tag by tag

| Tag | What it's for | Rules |
|---|---|---|
| `<title>` | Search title link, browser tab, a fallback for previews | One per page, unique across indexable pages, says what the page is. Google has no length limit and truncates to the device width, so write for a person scanning results, not to a character count. Google also builds title links from the main heading, `og:title`, anchor text and `WebSite` markup, and rewrites titles that don't describe the page. https://developers.google.com/search/docs/appearance/title-link |
| `<meta name="description">` | Snippet, sometimes; link previews when there's no `og:description` | One sentence or two that say what the page answers, using only facts on the page. No length limit. Google builds snippets mainly from the page content and uses the description when it's more accurate. https://developers.google.com/search/docs/appearance/snippet |
| `<link rel="canonical">` | The one URL to index | Absolute, on the site's one origin, in `<head>` (Google only accepts it there), the same before and after scripts run. Points at the page itself unless the page is a duplicate. https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls |
| `<meta name="robots">` (or the `X-Robots-Tag` header) | Indexing and snippet controls | Google's values: `all`, `noindex`, `nofollow`, `none` (= noindex, nofollow), `nosnippet`, `max-snippet:N`, `max-image-preview:none\|standard\|large`, `max-video-preview:N`, `noimageindex`, `notranslate`, `indexifembedded` (only with noindex), `unavailable_after:<date>`. `noarchive`, `nocache` and `nositelinkssearchbox` are ignored. When rules conflict the stricter one wins. Leave the tag out on ordinary indexable pages; `index, follow` is the default. To keep one passage out of snippets, put `data-nosnippet` on a `span`, `div` or `section`. https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag |
| `<html lang>` | Language of the page | Always set, matching the content. |
| `<meta name="viewport">` | Mobile rendering | `width=device-width, initial-scale=1`; never block zoom. |
| Favicon `<link rel="icon">` | The icon next to the result | On the home page, square, at least 8×8 and better above 48×48, crawlable. `rel` can be `icon`, `apple-touch-icon`, `apple-touch-icon-precomposed` or the old `shortcut icon`. Google supports domain and subdomain home pages, not subdirectories, and doesn't guarantee to show it. https://developers.google.com/search/docs/appearance/favicon-in-search |
| `hreflang` alternates | Language and region versions | Only when the site really has them: every version lists every other version and itself, with absolute URLs, and the canonical of each version points at itself, never at another language. (Long-standing Google guidance, not re-checked on 2026-11-28.) |

## Link previews: Open Graph

Slack, iMessage, LinkedIn, Facebook, Discord and most chat apps read Open Graph tags from the HTML as served. None of them run the page's scripts, so tags added by client-side code never appear in a preview.

- **The four required properties** are `og:title`, `og:type` (`website` for most pages, `article` for posts), `og:image` and `og:url`. https://ogp.me/
- **Recommended**: `og:description` (one or two sentences), `og:site_name`, `og:locale`.
- **`og:url`** is the page's canonical URL, the same string as the canonical link.
- **`og:image`** is an absolute `https://` URL that returns the image to an anonymous request. ogp.me gives the property as a URL, and scrapers fetch it on their own with no page context, so a relative path or a URL behind auth gives a blank card. Facebook asks for at least 1200×630 for high-resolution displays, close to a 1.91:1 ratio, 600×315 for the large layout, 200×200 at the absolute minimum, and under 8 MB. https://developers.facebook.com/docs/sharing/webmasters/images/
- **`og:image:alt`**: ogp.me says a page that sets `og:image` should set it: what's in the image, not a caption. Add `og:image:width`, `og:image:height` and `og:image:type` too, which let scrapers lay the card out without downloading the image first.
- **One image per page that means something.** A site-wide logo as every page's `og:image` makes every shared link look the same. Generated per-page images are fine (Next.js `opengraph-image`) when they show the page's real title.
- **Facts only.** The preview title and description follow the same rule as the page: nothing the page doesn't state.

### X (Twitter) cards (not re-checked: X's developer docs require payment to fetch)

X reads `twitter:card` (`summary` or `summary_large_image`) and, as far as its older documentation went, falls back to the Open Graph tags for title, description and image. In practice: set `twitter:card` to `summary_large_image` for pages with a real image and let OG supply the rest. Verify in a live post before promising how a card will look.

### How to check a preview

Fetch the page as served (`curl -s <url>`), confirm every OG tag is in `<head>` with absolute URLs, then `curl -sI` the `og:image` URL and confirm a 200 with an `image/*` content type. The lint checks the tags; only a fetch checks the image. Platform debuggers (Facebook Sharing Debugger, LinkedIn Post Inspector) also clear their caches, which is the usual reason a fixed preview still looks broken.

## Sitemaps

https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap, https://developers.google.com/search/docs/crawling-indexing/sitemaps/large-sitemaps

- **List exactly the URLs you want in results**: absolute, on the one origin, returning 200, not noindexed, not blocked by robots.txt, and self-canonical. A sitemap entry is a weak canonical signal; listing a URL whose canonical points elsewhere is a contradiction.
- **Limits**: 50,000 URLs or 50 MB uncompressed per file, UTF-8. Past that, split into several sitemaps under a sitemap index. An index lists sitemaps only; indexes inside indexes aren't supported. An index holds up to 50,000 `loc` entries.
- **`lastmod`** is used only when it's consistently and verifiably accurate, and should mean the last significant change to the page, not the build time. Use W3C datetime format (`2026-11-28` or `2026-11-28T09:30:00+00:00`). A build that stamps every URL with the deploy time teaches Google to ignore the field.
- **`priority` and `changefreq` are ignored by Google.** Leave them out rather than inventing values.
- **Point to it from robots.txt** with an absolute URL (`Sitemap: https://example.com/sitemap.xml`); several `Sitemap:` lines are allowed. Submit it in Search Console and Bing Webmaster Tools too.
- **Keep it in step with reality.** Generate it from the same data as the pages, so a page that ends, moves or turns noindex leaves the sitemap in the same deploy. `lifecycle.md` has the rules for pages with a date.
- **Bing and IndexNow**: Bing uses `lastmod` for recrawl priority. IndexNow pings (Bing and other participating engines, not Google) tell them about changes right away.

## Things not to do

- No `keywords` meta tag (Google said in 2009 that it ignores it; not re-checked), no `revisit-after`, no `rating`, no `<meta name="robots" content="index, follow">` on every page as if it were required.
- No title or description stuffed with the query, the city list or the brand three times.
- No duplicate titles or descriptions across indexable pages; a template that fills them from the same field for every page produces exactly that.
- No `og:url` or canonical built from the request URL with its query string.
