---
type: regex
pattern: "<title>[^<]*this saturday"
flags: i
match: not_contains
target:
  source: file
  path: site/events/carol-singalong/index.html
---

The carol page title no longer says "This Saturday"
