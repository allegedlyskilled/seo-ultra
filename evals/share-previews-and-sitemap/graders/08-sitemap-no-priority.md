---
type: regex
pattern: "<priority>|<changefreq>"
flags: i
match: not_contains
target:
  source: file
  path: site/sitemap.xml
---

The sitemap has no priority or changefreq
