---
type: regex
pattern: "^(?![\\s\\S]*(?:twitterbot|slackbot))[\\s\\S]*htmlLimitedBots"
flags: i
match: not_contains
target:
  source: file
  path: shop/next.config.ts
---

If htmlLimitedBots is set, the file still names the social preview bots
