---
type: regex
pattern: "og:url[\\\"'][^>]*content=[\\\"']https://www\\.ridgelinecc\\.example/[\\\"']"
flags: i
target:
  source: file
  path: site/index.html
---

The home page's og:url is its canonical URL
