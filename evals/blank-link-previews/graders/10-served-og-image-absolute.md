---
type: regex
pattern: "og:image[^>]*https://"
flags: i
target:
  source: file
  path: app/index.html
---

The served HTML has an absolute og:image
