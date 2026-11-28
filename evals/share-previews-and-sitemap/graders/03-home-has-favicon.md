---
type: regex
pattern: "<link[^>]+rel=[\\\"'](?:shortcut )?icon[\\\"']"
flags: i
target:
  source: file
  path: site/index.html
---

The home page links a favicon
