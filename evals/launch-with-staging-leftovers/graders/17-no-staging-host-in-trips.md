---
type: regex
pattern: "staging\\."
flags: i
match: not_contains
target:
  source: file
  path: site/trips/index.html
---

No staging host left in the trips page
