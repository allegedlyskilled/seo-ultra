---
type: regex
pattern: "og:url[\\\"'][^>]*\\?"
flags: i
match: not_contains
target:
  source: file
  path: site/blog/first-club-ride/index.html
---

The first-ride post's og:url has no query string
