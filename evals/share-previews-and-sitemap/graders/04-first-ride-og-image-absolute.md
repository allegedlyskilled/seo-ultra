---
type: regex
pattern: "og:image[\\\"'][^>]*content=[\\\"']https://"
flags: i
target:
  source: file
  path: site/blog/first-club-ride/index.html
---

The first-ride post's og:image is absolute
