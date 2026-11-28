---
type: regex
pattern: "<meta[^>]+name=[\"']description"
flags: i
target:
  source: file
  path: app/index.html
---

The served HTML has a meta description
