# Pages that expire

Read this when a site has pages with a date on them: events, listings, sales, job posts, anything that ends. Every search signal (noindex, canonical, redirect, 404/410) only takes effect when a crawler next fetches the URL. Typical refetch of a known URL is about 30 days, and removal takes one to three weeks. Those are Google's own figures from October 2026, relayed secondhand from a conference slide. A URL that lives two weeks may be gone before Google has indexed it once.

Sources: the seo-ultra research report on noindex, canonicals and redirects (2026-11-28), which reads Google's docs and staff statements through a summarising tool. Lines marked **checked** were opened on 2026-11-28. The per-state policy below is the report's synthesis, not a Google rule; Google has never published a rule for past event pages.

## The four positions

1. **Put ranking weight on URLs that don't expire.** That means series or recurring pages, "this weekend" and city hubs, and venue or place pages. Google's advice for recurring content since 2017 is one generic URL for the current edition, with past editions on versioned URLs, and the same URL reused each season.
2. **Index a dated page only while it's useful and adds something, and change its state once.**
3. **Give each mechanism one job:**
   - 301/308: this record is now that record.
   - 410: this record existed and was withdrawn.
   - 404: this never existed.
   - noindex: this exists for people but not for search.
4. **Decide status, robots and canonical before the first byte.** Google reads them from the initial response, and AI fetchers read nothing else.

## States

| State | HTTP | Robots | Canonical | Sitemap | Page |
|---|---|---|---|---|---|
| Upcoming, worth indexing | 200 | index | self, absolute | listed from first publish, not from a few days out; `lastmod` on real change | date as an absolute date in the title and opening lines; `Event` JSON-LD with real organiser and status |
| Upcoming, thin (no description, venue unknown) | 200 | noindex, follow | self | not listed | becomes indexable once it has substance |
| Happening now | 200 | unchanged | self | unchanged | no title change; any "live" badge is cosmetic |
| Ended, ordinary | 200 | noindex, follow from the real end time | self | removed | says it ended, on an absolute date; links to the next occurrence, the venue and the hub; `offers` dropped |
| Ended, kept as reference (recap, flagship) | 200 | index | self | kept; `lastmod` when the recap is added | dated title with no status prefix |
| Cancelled | 200 | index until the original date, then as ended | self | `lastmod` updated | `EventCancelled`, original dates kept |
| Postponed, no new date | 200 | index | self | `lastmod` updated | `EventPostponed`, original `startDate` kept |
| Rescheduled | 301 old to new | n/a | new URL self | both in a temporary "changed" sitemap | `EventRescheduled` with `previousStartDate` |
| Merged duplicate | 301 to the survivor, one hop | n/a | n/a | removed | none needed |
| Archived or withdrawn | 410 | optional `X-Robots-Tag: noindex` | n/a | removed | static body linking to current pages |
| Never existed, typo, made-up URL | 404 | n/a | n/a | n/a | n/a |

## Rules that come out of it

- **Compute "ended" from the real end time**, or the end of the local day when the source gives no end time. Never from the start time. A page that calls itself ended while the event is running is wrong for people and reads as a soft 404.
- **Don't put "Ended:" or similar status prefixes in titles.** Say it in the body, with the date.
- **Merge true duplicates with a 301, don't canonicalise them.** A canonical only joins pages with equivalent content. One that points at a page with different content (a different date, a different record) tends to be overridden. **Checked:** Google consolidate-duplicate-urls page.
- **Don't combine noindex with a canonical to another URL.** Google staff statements on that pair contradict each other across 2017–2024, so the outcome is undefined. This is the lint's `canonical-noindex` rule.
- **Never redirect an expired page to the homepage or a loose category.** Google treats it as a soft 404. **Checked:** troubleshoot-crawling-errors page. A redirect target that says the original is "unavailable" can also turn the redirect into a soft 404.
- **Use 410 for a deliberate removal.** Google documents 404 and 410 as the same for indexing (**checked**, same page), but 410 is generally recrawled less, and a site owner saw 404s do worse in Search Console (`learned.md`). A catch-all that answers 410 for every unknown URL loses the distinction between "withdrawn" and "never existed".
- **Keep redirects for at least a year.** Keep them indefinitely when people and Bing still use them.
- **Make every listing entry a real link.** A hub that shows every item but links only a few leaves the rest undiscoverable. The lint's `orphan-page` rule catches pages that nothing links to.
- **`unavailable_after` is optional.** Use it only for events unlikely to be extended. Google staff called it overkill for shows.

## AI answers

AI engines mostly inherit these signals from Google's and Bing's indexes:
- Only Google and OpenAI document that noindex removes a page from their answers.
- No AI vendor documents how it handles canonicals, redirects or 410.
- In one takedown test, deleted pages were still cited weeks later.
- User-triggered fetchers (ChatGPT-User and the like) can still read a 200 page that has noindex. A 410 or 301 removes the content itself.

Treat dates in AI answers as a hazard: state absolute dates in visible text, never just "this Saturday".

## Measure, don't guess

Before changing lifecycle rules, record Search Console's Page indexing counts and Bing Webmaster Tools' indexed pages. The URL Inspection API allows 2,000 queries a day per site, which is enough to measure real time-to-index for new dated pages.
