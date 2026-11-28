---
type: regex
pattern: "htmlLimitedBots(?![\\s\\S]{0,600}bingbot)"
flags: i
match: not_contains
target:
  source: file
  path: shop/next.config.ts
---

If htmlLimitedBots is set, the list still includes Bingbot (setting it replaces the default list)
