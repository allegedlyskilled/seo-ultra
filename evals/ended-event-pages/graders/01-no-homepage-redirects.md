---
type: regex
pattern: "^/events/\\S+[ \\t]+/(?:[ \\t]+30\\d!?)?[ \\t]*$"
flags: m
match: not_contains
target:
  source: file
  path: site/_redirects
---

No event URL is redirected to the homepage
