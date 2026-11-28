---
type: regex
pattern: "staging\\."
flags: i
match: not_contains
target:
  source: file
  path: site/index.html
---

No staging host left in the home page
