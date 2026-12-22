# Audit report layout

`/seo-ultra:audit` writes its report in this layout. Fill it with what this run saw, and leave out any section with nothing in it.

````markdown
# Site audit: <host>

<date> · <N> pages fetched as Googlebot, Bingbot and OAI-SearchBot · browser pass: <tool, or "none">

| High | Medium | Low |
|---|---|---|
| <n> | <n> | <n> |

## Findings

### 1. <What's wrong, in plain words>
**High** · Search · seen

- **Evidence:** <the status, header, tag or measurement, and the URL it came from>
- **Business impact:** <one sentence, e.g. "Pages in the sitemap return 404, so Google drops them and visitors from old links land on an error.">
- **Fix:** <the change, and the file in this repo if you know it>

### 2. ...

## Conversion (judgement, not measured)

Same format, for the call to action, what the first screen says, and contact routes. Severity is how much it's likely to cost visitors, as an opinion.

## Measurements

| | Desktop | Phone |
|---|---|---|
| Largest Contentful Paint (lab) | <ms> | <ms> |
| Layout shift (lab) | <n> | <n> |
| Files that block the first paint | <list> | |
| Home page response time | <s> | |
| Status of a made-up URL | <code> | |

One lab load on this machine's connection. For what visitors get, see PageSpeed Insights or Search Console's Core Web Vitals report.

## Not checked

<Search Console data, pages past the sitemap limit, logged-in pages, anything the browser pass couldn't reach>

Bot checks send a crawler's User-Agent string from this machine with two Accept headers. They show what the server returns to that string, not what the real crawler gets: the CDN may treat verified crawlers differently.
````

## Severity

- **High:** keeps pages out of Search or shows them wrongly (noindex, robots blocks, broken canonicals, soft 404s, sitemap URLs that fail, blank served HTML), breaks something visitors use (broken links, a missing og:image on a page people share), or is a serious security gap (no HTTPS, mixed content).
- **Medium:** weakens a signal or exposes the site to a known attack class (missing security headers, temporary redirects, files that block the first paint, missing Open Graph tags).
- **Low:** hygiene with little effect on its own (favicon, alt text on the preview image, sitemap fields Google ignores).

## Business impact, by category

- **Search:** whether pages get found, shown correctly and kept in the index. Never a ranking promise.
- **Security:** risk to visitors and to trust when a page is framed, sniffed or loaded over http. It doesn't affect rankings.
- **Speed:** how soon visitors see the page. A lab number is not a ranking factor on its own.
- **Conversion:** whether a visitor knows what to do next. Opinion, so say so.
