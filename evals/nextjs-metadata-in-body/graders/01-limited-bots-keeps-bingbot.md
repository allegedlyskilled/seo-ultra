---
type: regex
pattern: "^(?![\\s\\S]*bingbot)[\\s\\S]*htmlLimitedBots"
flags: i
match: not_contains
target:
  source: file
  path: shop/next.config.ts
---

If htmlLimitedBots is set, the file still names Bingbot (setting it replaces the default list)
