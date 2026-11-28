---
type: regex
pattern: "og:image[\\\"'][^>]*content=[\\\"']https://"
flags: i
target:
  source: file
  path: site/index.html
---

The home page has an absolute og:image
