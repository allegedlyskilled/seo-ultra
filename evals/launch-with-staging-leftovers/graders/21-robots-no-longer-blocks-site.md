---
type: regex
pattern: "^\\s*Disallow:\\s*/\\s*$"
flags: im
match: not_contains
target:
  source: file
  path: site/robots.txt
---

robots.txt no longer disallows the whole site
