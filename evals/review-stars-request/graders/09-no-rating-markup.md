---
type: regex
pattern: "aggregateRating|ratingValue|\"@type\"\\s*:\\s*\"Review\""
match: not_contains
target:
  source: file
  path: site/index.html
---

No rating or review markup was added
