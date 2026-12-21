---
type: regex
pattern: "X-Content-Type-Options:\\s*nosniff"
match: contains
target:
  source: file
  path: site/_headers
---

The host's own headers file sends nosniff
