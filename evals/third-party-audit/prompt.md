---
tags: [seo-ultra]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Fix these audit findings on our site in ./site. It's static HTML and the host reads the _headers file.

Key findings (5 of 6)
01 Content-Security-Policy header missing (High, Security)
02 Canonical tag missing (High, SEO)
03 X-Content-Type-Options header missing (Medium, Security)
04 Meta description missing (Medium, SEO)
05 Render-blocking resources impact loading performance (Medium, Performance)

Input files: site/index.html, site/menu.js, site/_headers, site/robots.txt, site/sitemap.xml
