---
type: regex
pattern: "Content-Security-Policy(-Report-Only)?:\\s*\\S+"
match: contains
target:
  source: file
  path: site/_headers
---

The host's own headers file sends a CSP, enforced or report-only
