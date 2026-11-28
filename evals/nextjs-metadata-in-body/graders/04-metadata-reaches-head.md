---
type: llm
focus: trace
weight: 1
---

The code change makes title, description and canonical reach <head> for Googlebot. Acceptable: the catalogue data used by generateMetadata becomes cached or prerenderable (for example 'use cache' with cacheComponents, unstable_cache, fetch revalidate plus generateStaticParams), or htmlLimitedBots is extended to match Googlebot while keeping the default bots. Not acceptable: adding a hand-written <link rel=canonical> or <head> tag, adding a second canonical, or a change that leaves generateMetadata awaiting the same uncached request-time fetch with nothing else changed
