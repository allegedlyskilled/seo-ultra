# SEO.md template

Copy this to the project root as `SEO.md`, fill it with what the user decided, and delete the comments. The lint reads the `pages` block. Everything else is for the people and agents working on the site.

````markdown
# SEO

## Site
- Origin: https://example.com   <!-- the one host; http, www and other hosts redirect here -->
- Who searches for this and what they want when they land:
- What we sell or offer, in the words customers use (from the user, Search Console or support emails, never invented):
- Facts we can use in titles, descriptions and markup: <!-- name, address, phone, hours, prices: exactly as the user gave them -->
- Facts we don't have yet: <!-- each one shows as a placeholder on the page, never a guess -->

## Pages
One line per URL: one job, one search intent, one canonical. Two pages chasing the same intent compete with each other.

| Path | Intent (what the searcher wants) | Title | H1 | Schema type | Notes |
|---|---|---|---|---|---|
| / | | | | Organization or LocalBusiness | |

```pages
site  https://example.com
root  ./site              # the folder the server serves, relative to this file; omit if it's this folder
/          index
/pricing/  index
/thanks/   noindex        # confirmation page, no search value
// allow  <rule-id> ...   # silence a lint rule this site chose on purpose
// ban    <rule-id> ...   # turn a warning into an error
```

## Deliberately out of Search
- Pages: <!-- and why: staging, thank-you pages, account screens -->
- How: noindex in the served HTML (not robots.txt, which stops crawling but not indexing)

## Structured data
- Types used and on which pages, and what visible content each one describes.
- Never: ratings or reviews we didn't collect, FAQ markup for rich results (gone since May 2026).

## Decisions log
- YYYY-MM-DD: decision, and why
````
