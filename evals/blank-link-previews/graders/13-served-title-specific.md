---
type: regex
pattern: "<title>\\s*Tide Table\\s*</title>"
flags: i
match: not_contains
target:
  source: file
  path: app/index.html
---

The served title is more than the bare app name
