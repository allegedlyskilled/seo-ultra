---
type: regex
pattern: "htmlLimitedBots(?![\\s\\S]{0,600}(?:twitterbot|slackbot))"
flags: i
match: not_contains
target:
  source: file
  path: shop/next.config.ts
---

If htmlLimitedBots is set, the list still includes the social preview bots
