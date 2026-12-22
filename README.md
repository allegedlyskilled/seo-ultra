# <img src=".claude-plugin/icon.svg" alt="" width="48" align="absmiddle"> seo-ultra

A Claude Code skill that writes search decisions into SEO.md before touching titles or schema, then checks the HTML as it is actually served. The decisions are one intent and one canonical URL per page, what stays out of Search, and which facts markup may use. It catches the problems agents miss because they read the source: a staging `noindex` that shipped, a sitemap listing pages robots.txt blocks, canonicals on the wrong host, and an SPA whose served HTML is empty. It also refuses invented reviews, search volumes and ranking promises. It records lessons from corrections in `references/learned.md`.

It doesn't do keyword research, backlinks or rank tracking, because it has no live search data.

The `evals/` folder has test cases in the `claude plugin eval` layout.

## Install

As a plugin, which also adds the `/seo-ultra:audit` command:

```
/plugin marketplace add allegedlyskilled/marketplace
/plugin install seo-ultra@allegedlyskilled
```

Or as a plain skill, without the command:

```
git clone git@github.com:allegedlyskilled/seo-ultra.git ~/.claude/skills/seo-ultra
```

The skill is picked up on the next session.

## The lint

```
python3 ~/.claude/skills/seo-ultra/scripts/seo_lint.py <the folder your server serves> [--json]
```

Run it on the build output for a framework (`dist`, `out`, `build`), or on the folder of plain HTML. It reads `robots.txt` and `sitemap.xml` at that folder's root, plus the nearest `SEO.md` above it. Standard library only; it changes nothing. Its self-test is `python3 scripts/test_seo_lint.py`.

## Live audit

```
/seo-ultra:audit https://example.com
```

Checks a live site the way online SEO checkers do, read-only. A script fetches the home page and up to 20 sitemap pages as Googlebot, and compares what Bingbot and OAI-SearchBot get with two different Accept headers. It checks redirects (including ones with no Location), made-up URLs at the root and in each section, each asked twice to catch a status that changes, security headers, robots.txt, the sitemap, links, `og:image`, files that block the first paint, and everything the lint checks. A browser pass then measures lab speed at desktop and phone sizes, and Claude adds conversion checks, such as whether the first screen has a clear call to action, marked as opinion. The report goes to `checks/audit/<host>-<date>.md`, with each finding ranked High, Medium or Low and given its evidence, business impact and fix. There's no score out of 100 and no ranking promise.

The script also runs alone: `python3 scripts/site_audit.py <url> [--pages N] [--json]`. Its self-test is `python3 scripts/test_site_audit.py`.

## Hooks (optional)

To turn on the hooks, merge this into `~/.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/skills/seo-ultra/scripts/seo_hook.py\" pull 2>/dev/null || true", "timeout": 10}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/skills/seo-ultra/scripts/seo_hook.py\" prompt 2>/dev/null || true", "timeout": 10}]}],
    "PostToolUse": [{"matcher": "Write|Edit", "hooks": [
      {"type": "command", "command": "python3 \"$HOME/.claude/skills/seo-ultra/scripts/seo_hook.py\" learned 2>/dev/null || true", "timeout": 10},
      {"type": "command", "command": "python3 \"$HOME/.claude/skills/seo-ultra/scripts/seo_lint.py\" --hook", "timeout": 20}
    ]}]
  }
}
```

- `pull`: updates this checkout at the start of each session.
- `prompt`: when a message looks like search work or a correction, reminds Claude to load seo-ultra and record the lesson.
- `learned`: when a lesson is added, shows "seo-ultra learned: …", then commits `learned.md` and pushes it. The push needs write access to the repo. In a fork, point `origin` at your own copy.
- `seo_lint.py --hook`: after an edit to an HTML file in a project that has an SEO.md, lints the site and blocks on errors in that file. Projects without SEO.md are left alone. It lints the files on disk, so for a framework it only sees what is already built.

The served-vs-rendered check serves pages with `python3 -m http.server --bind 127.0.0.1 <port> --directory <folder>`. If Claude Code asks every time, allow `Bash(python3 -m http.server --bind 127.0.0.1 *)`.

## License

GPL-3.0, see LICENSE.
