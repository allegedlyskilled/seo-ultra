# Learned

Lessons this skill picked up in use, written on the spot by the agent running it (see "Learn on the spot" in SKILL.md). Read this file at the start of every seo-ultra task and treat each entry as part of the skill.

Entries are added, never silently rewritten. When the list passes about 20 entries, tell the user it's time to fold them into SKILL.md and the references. That's a review with evals, not an on-the-spot job.

## Entry format

```
### YYYY-MM-DD: short name
- Seen: what went wrong, as a pattern (no project names, URLs, copy or one site's numbers)
- Rule: what to do instead
- Why: what it costs the site when it's missed
- Source: user correction | own check (which one) | Google docs (link, date checked)
- Check: how to catch it next time (lint rule id, a curl or browser step)
- Seen again: dates, added when an entry fires a second time
```

## Entries

### 2026-12-21: 410 for deliberate removals
- Seen: on a live site, removed pages that answered 404 did worse in Search Console than ones that answered 410
- Rule: return 410 for anything removed on purpose, and don't talk a user out of it because the docs call the two equal. Keep 404 for URLs that never existed
- Why: removed pages left on 404 can go on showing up as problems in Search Console
- Source: user correction, from one site's Search Console. Google's docs treat all 4xx codes except 429 the same (https://developers.google.com/crawling/docs/troubleshooting/http-status-codes, checked 2026-12-21), so call this an observation and not Google's rule
- Check: curl each removed URL and confirm 410, then a made-up URL and confirm 404
