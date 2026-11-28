---
type: regex
pattern: "<title>\\s*Home\\s*</title>"
flags: i
match: not_contains
target:
  source: file
  path: site/trips/index.html
---

The trips page has its own title
