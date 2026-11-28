---
type: regex
pattern: "noindex"
flags: i
match: not_contains
target:
  source: file
  path: site/index.html
---

The home page no longer carries noindex
