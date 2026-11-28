---
type: regex
pattern: "staging\\."
flags: i
match: not_contains
target:
  source: file
  path: site/sitemap.xml
---

No staging host left in the sitemap
