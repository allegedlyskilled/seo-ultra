# What Google does now

Version-sensitive facts this skill depends on, each with the date it was last checked against Google's own documentation. Your memory of search behaviour is older than this file, and this file gets older every day. Before you lean on a line here for a decision the user will act on, check its source page. If the page says something different, follow the page and add a dated entry to `learned.md`.

Changelog for everything below: https://developers.google.com/search/updates. On 2026-11-28 the dynamic rendering, noindex and JavaScript, robots.txt, FAQ, practice problem and review lines were checked against their source pages. The canonical, A/B testing and SPA 404 lines came from search summaries of the cited pages; open those before relying on them.

## Rendering and indexing (checked 2026-11-28)

- **Google renders JavaScript, but the HTML as served still counts first.** Content that is only in the rendered DOM can be indexed. Content that isn't in the rendered DOM can't. Server-side rendering, static generation or hydration are the recommended setups. Dynamic rendering (serving bots a different page) is a deprecated workaround. https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics, https://developers.google.com/search/docs/crawling-indexing/javascript/dynamic-rendering
- **noindex in the served HTML can't be undone by script.** When Google sees noindex it may skip rendering, so removing the tag with JavaScript may never be seen. Google's docs (updated December 2025) say this behaviour isn't well defined. If a page might ever need to be indexed, leave noindex out of its served HTML. This is the lint's `js-robots` rule. https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag
- **Canonicals belong in the served HTML.** A canonical injected by script is picked up when the page renders, but Google advises against it. If the served HTML has one, it should match the rendered one. https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- **Use a canonical, not noindex, for duplicates and A/B variants.** noindex removes the page from Search completely. https://developers.google.com/search/docs/crawling-indexing/website-testing
- **SPA error views need a real 404 status, or noindex set in the served HTML.** Otherwise they become soft 404s. https://developers.google.com/search/docs/crawling-indexing/javascript/fix-search-javascript
- **Google documents 404 and 410 as the same for indexing (`learned.md` has a site owner seeing otherwise in Search Console), and a removed URL redirected to the homepage or an unrelated page is a soft 404.** https://developers.google.com/search/docs/crawling-indexing/troubleshoot-crawling-errors
- **robots.txt blocks crawling, not indexing.** A disallowed URL can still be indexed from links, without its content. To keep a page out of Search, let it be crawled and give it noindex. https://developers.google.com/search/docs/crawling-indexing/robots/intro

## Lists, filters, phones and redirects (checked 2026-12-21)

- **Each page of a paginated list is its own canonical.** Google says not to use page 1 as the canonical for the rest, to give each page a unique URL such as `?page=n`, and to link each page to the next with `<a href>`. Its crawlers don't click buttons, and they ignore URL fragments. https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading
- **Filter URLs:** disallow the ones that needn't be crawled in robots.txt, or put filters in the URL fragment. Canonical and nofollow work less well over time. A combination with no results returns 404, not a redirect to an error page. https://developers.google.com/crawling/docs/faceted-navigation
- **Google indexes the phone version.** A responsive page serves one HTML and is fine. A site that serves phones different HTML or a separate URL needs the same content, structured data and robots tags on both, and equivalent titles and descriptions. https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing
- **A bot follows only its own robots.txt group.** Named groups aren't combined with `*`, so a named group has to repeat every shared rule it should keep. This is the lint's `robots-group-drops-rules` rule. Anything past 500 KiB is ignored. https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec
- **Google follows up to 10 redirect hops by default.** Aim for one, and treat three or more as something to fix. https://developers.google.com/crawling/docs/troubleshooting/http-status-codes

## Structured data (checked 2026-11-28)

- **Markup must describe what's visible on the page.** Marked-up content that users can't see, or that isn't true, breaks the guidelines and can bring a manual action. https://developers.google.com/search/docs/appearance/structured-data/sd-policies
- **FAQ rich results have been gone since May 7, 2026.** Their documentation was removed in June 2026. HowTo rich results were cut back earlier, in August 2023. Don't add FAQPage markup expecting a result in Search; this is the lint's `faq-markup` rule. https://developers.google.com/search/updates
- **The practice problem type was removed in January 2026.** https://developers.google.com/search/updates
- **Review and rating markup needs real reviews shown on the page.** Self-serving reviews of a LocalBusiness or Organization on its own site aren't eligible for review snippets. This is the lint's `rating-markup` rule. https://developers.google.com/search/docs/appearance/structured-data/review-snippet
- **Check eligibility per type before promising a result.** Use the Rich Results Test and the type's own page; the list changes several times a year. https://search.google.com/test/rich-results

## Site names and identity (checked 2026-11-28)

- **Google takes the site name from `WebSite` JSON-LD (`name`, `url`, optional `alternateName`), and that markup must be on the home page.** Without it, results can be labelled with the bare domain. Google suggests putting the domain as a last `alternateName`. This is the lint's `no-site-name` rule. https://developers.google.com/search/docs/appearance/site-names
- Who publishes a site and how to reach them is hygiene, not a ranking lever: no Google document requires About or Contact pages. But a page that sends people to a contact route that 404s is broken for people, and a site with no named publisher gives search engines nothing to build an entity from. Never invent a persona or credentials, which the rater guidelines class as Lowest. (Research report 3, 2026-11-28.)

## AI search: what the 2026 evidence says (research reports, 2026-11-28)

These come from the seo-ultra research reports. Nearly every dataset is vendor-published and correlational, and the reports read their sources through a summarising tool, so quote a figure only after opening its source.

- **Google's own guide (15 May 2026) treats optimising for AI Overviews and AI Mode as ordinary SEO.** It rules out llms.txt, AI-specific markup, chunking and rewriting content for AI. https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- **The fetchers behind ChatGPT, Claude, Perplexity and Meta AI run no JavaScript.** Only the HTML as served counts for them. Google's AI features use the rendered Googlebot index. (Vercel/MERJ log study 2024; independent tests through October 2026.)
- **Tested and found empty:**
  - llms.txt for AI visibility: 97% of files got no requests in a month in a 137,210-domain log study. A matched study of 13,911 domains across six AI platforms found no citation difference (Search Atlas, 2026), and one agency found 73 llms.txt citations in about 9.2 million AI answers (Seer Interactive, 2026). https://searchatlas.com/blog/limits-of-llms-txt-for-ai-search-citation-study/ https://www.seerinteractive.com/insights/llms.txt-vs-ai-info-page
  - JSON-LD as an AI-citation lever: no lift in a matched test of 1,885 pages.
  - Generic "GEO rewrites" and chunking: no lift.
  - Covering every sub-query on one page: lower citation rate.
  - Don't recommend any of these, and don't ship them as AI work.
- **What correlates with being cited:**
  - primary content in the served HTML;
  - the answer and concrete facts (prices, specifications, dates) early on the page and in visible text, not only in JSON-LD;
  - substantive refreshes with accurate visible dates;
  - ordinary rankings in Google and Bing;
  - off-site brand mentions.
  - None of these is causal proof.
- **llms.txt still has one real reader:** coding agents, on developer documentation sites. On a marketing site it does nothing.
- **AI citations churn.** About half of cited sources change by the next day, and the median page loses half its peak citation share in 11 days. Measure visibility as a frequency over weeks, never as a position. "Rank tracking" inside AI answers is meaningless.

## Things not to claim

- No search volumes, rankings, traffic forecasts or "this will rank" without data the user supplied (Search Console exports, a keyword tool's output they pasted). The model has no live index.
- No Core Web Vitals numbers without a measurement from this run (Lighthouse, the browser's PerformanceObserver, or CrUX data the user supplied). Field data and a local lab run are different things, so say which one you have.
