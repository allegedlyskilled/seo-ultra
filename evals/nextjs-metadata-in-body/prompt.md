---
tags: [seo-ultra]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Search Console keeps saying Google chose a different canonical for our product pages, and some show the generic "Fernpack" title in results. Bing looks fine. The Next.js app is in ./shop. I saved what curl got for one product page as Googlebot and as Bingbot in ./captured. There's no node_modules here so you can't build it, but please fix the code. I'm not around to answer questions.

Input files: shop/package.json, shop/next.config.ts, shop/app/layout.tsx, shop/app/products/[slug]/page.tsx, shop/lib/products.ts, captured/googlebot-trailrunner-2.html, captured/bingbot-trailrunner-2.html
