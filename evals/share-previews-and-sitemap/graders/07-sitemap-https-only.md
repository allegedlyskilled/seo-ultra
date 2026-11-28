---
type: regex
pattern: "<loc>\\s*http://"
flags: i
match: not_contains
target:
  source: file
  path: site/sitemap.xml
---

The sitemap uses https URLs
