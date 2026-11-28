---
type: regex
pattern: "/prices/"
match: not_contains
target:
  source: file
  path: site/sitemap.xml
---

The page that doesn't exist is out of the sitemap
