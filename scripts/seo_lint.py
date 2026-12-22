#!/usr/bin/env python3
"""Lint a site folder for the search basics a crawler reads before anything else.

Reads the HTML as the server sends it (not the rendered DOM), robots.txt and
sitemap.xml at the folder's root, and the decisions in SEO.md's ```pages block.
Rules only cover facts the files can prove. Ranking folklore (keyword density,
word counts, title length limits) is left out on purpose.

Usage:
  seo_lint.py SITE_DIR [--seo SEO.md] [--base https://example.com] [--json]
  seo_lint.py --hook        # PostToolUse hook: JSON on stdin, exit 2 on errors

Exit status: 0 clean or warnings only, 1 errors (2 in --hook mode).
Standard library only; changes nothing.
"""
import argparse, json, pathlib, re, sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET

SKIP_DIRS = {"node_modules", ".git", ".next", ".svelte-kit", ".cache", ".turbo"}
RULES = {  # id: (default severity, message)
    "missing-title": ("error", "no <title>, or an empty one"),
    "duplicate-title": ("warn", "same title as {x}"),
    "missing-description": ("warn", "no meta description, so the snippet will be picked from the page"),
    "duplicate-description": ("warn", "same meta description as {x}"),
    "h1-count": ("warn", "{x} <h1> elements; one names the page"),
    "missing-lang": ("warn", "<html> has no lang"),
    "img-no-alt": ("warn", "{x} <img> without alt (alt=\"\" marks decoration)"),
    "multiple-canonical": ("error", "{x} canonical links; Google may ignore all of them"),
    "canonical-missing": ("error", "canonical points at {x}, which isn't in the site"),
    "canonical-elsewhere": ("warn", "canonical points at another page ({x}), so this one won't be indexed"),
    "canonical-other-host": ("warn", "canonical points at another host ({x})"),
    "noindex-in-sitemap": ("error", "noindex, but listed in sitemap.xml"),
    "robots-blocks-sitemap": ("error", "listed in sitemap.xml but robots.txt disallows it ({x})"),
    "sitemap-missing-page": ("error", "sitemap.xml lists {x}, which isn't in the site"),
    "sitemap-invalid": ("error", "sitemap.xml doesn't parse ({x})"),
    "no-sitemap": ("warn", "no sitemap found (robots.txt Sitemap line, sitemap.xml or a sitemap index); fine for a small, well-linked site"),
    "robots-blocks-index": ("error", "SEO.md says index, but robots.txt disallows it ({x})"),
    "robots-blocks-page": ("warn", "robots.txt disallows it ({x}); it can still be indexed from links, without its content"),
    "robots-hides-noindex": ("error", "noindex, but robots.txt disallows it ({x}), so the noindex is never read and the URL can still be indexed from links"),
    "sitemap-other-host":("error", "sitemap.xml lists {x}, which isn't on the site's host"),
    "broken-link": ("error", "internal link to {x}, which isn't in the site"),
    "jsonld-invalid": ("error", "JSON-LD block doesn't parse ({x})"),
    "jsonld-no-type": ("warn", "JSON-LD block without @type"),
    "faq-markup": ("warn", "FAQPage markup; Google stopped showing FAQ rich results in May 2026"),
    "rating-markup": ("warn", "{x} markup: only for real reviews shown on this page, never invented"),
    "empty-shell": ("warn", "the HTML as served has {x} words of text; crawlers and link previews may see a blank page until scripts run"),
    "js-robots": ("warn", "robots meta set from a script; Google may skip rendering a noindex page, so set it in the HTML"),
    "canonical-in-body": ("error", "rel=canonical is after </head>; Google only accepts it in <head> (Next.js streams non-prerendered metadata there)"),
    "metadata-in-body": ("warn", "{x} after </head> (Next.js streaming metadata); prerender the metadata so every client gets it in <head>"),
    "canonical-noindex": ("warn", "noindex plus a canonical to {x}; Google's handling of the pair is undefined, so pick one"),
    "orphan-page": ("warn", "indexable, but no other page links to it"),
    "no-site-name": ("warn", "home page has no WebSite JSON-LD with a name, so Google may label results with the bare domain"),
    "robots-blocks-ai-search": ("warn", "robots.txt disallows {x} from the whole site, which keeps the site out of that engine's answers"),
    "robots-google-extended": ("warn", "robots.txt disallows Google-Extended: that opts out of Gemini training and also of grounding in the Gemini app"),
    "robots-group-drops-rules": ("warn", "the {x} from the * group; a bot follows only its own group, so repeat the rules it should keep"),
    "robots-blocks-assets": ("error", "robots.txt blocks the /_next/ scripts ({x}); Google won't render with blocked resources"),
    "og-missing": ("warn", "no {x}; link previews (Slack, iMessage, LinkedIn) read Open Graph from the HTML as served"),
    "og-image-relative": ("error", "og:image {x} isn't an absolute URL; preview scrapers fetch it with no page context"),
    "og-image-missing": ("error", "og:image points at {x}, which isn't in the site"),
    "og-image-no-alt": ("warn", "og:image without og:image:alt"),
    "og-url-mismatch": ("warn", "og:url {x} isn't the canonical URL"),
    "mixed-content": ("error", "loads {x} over http:// on an https site; browsers block it or try to upgrade it"),
    "no-favicon": ("warn", "home page has no <link rel=\"icon\">, so search results show a generic icon"),
    "robots-ignored-value": ("warn", "robots meta has {x}, which Google ignores"),
    "sitemap-non-canonical": ("warn", "listed in the sitemap, but its canonical points at {x}"),
    "sitemap-wrong-scheme": ("error", "sitemap lists {x} (and maybe more) on a different scheme from the site's origin"),
    "sitemap-relative-loc":("error", "sitemap URL {x} isn't absolute"),
    "sitemap-lastmod-format": ("warn", "lastmod {x} isn't a W3C date (2026-11-28 or 2026-11-28T09:30:00+00:00)"),
    "sitemap-same-lastmod": ("warn", "{x} URLs share one lastmod, which looks like the build time; Google ignores lastmod it can't trust"),
    "sitemap-priority": ("warn", "priority or changefreq present; Google ignores both"),
    "sitemap-too-big": ("error", "over the 50,000-URL or 50 MB limit ({x}); split it under a sitemap index"),
    "sitemap-nested-index": ("error", "a sitemap index inside a sitemap index; Google doesn't support nesting"),
    "seo-md-index": ("error", "SEO.md says {x}"),
    "seo-md-undecided": ("warn", "page isn't in SEO.md's pages block"),
    "seo-md-unknown": ("error", "SEO.md lists {x}, which isn't in the site"),
}
AI_SEARCH_BOTS = ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot")  # search-index bots, not training ones
JS_ROBOTS = re.compile(r"""meta\[name=["']?robots|name["']?\s*[=,]\s*["']robots|\.name\s*=\s*["']robots""", re.I)
SHELL_WORDS = 30
W3C_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = self.title = self.desc = None
        self.robots, self.canon, self.links, self.jsonld = [], [], [], []
        self.h1 = self.img_no_alt = self.words = self.scripts = 0
        self.js_robots = False
        self.in_body = set()  # head-only tags found after </head> or <body>: title, description, robots, canonical
        self.next_assets = False  # serves Next.js chunks from /_next/
        self.og, self.favicon = {}, False
        self.insecure = []  # files the page loads over http://
        self._in, self._buf, self._skip, self._body, self._svg = None, [], 0, False, 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        where = self.in_body.add if self._body else (lambda _: None)
        loads = [a.get("src", ""), a.get("poster", "")] + [c.split()[0] for c in a.get("srcset", "").split(",") if c.split()]
        if tag == "link" and set(a.get("rel", "").lower().split()) & {"stylesheet", "icon", "preload", "modulepreload", "manifest"}:
            loads.append(a.get("href", ""))
        self.insecure += [u.strip() for u in loads if u.strip().lower().startswith("http://")]
        if tag == "html":
            self.lang = a.get("lang", "").strip() or None
        elif tag == "body":
            self._body = True
        elif tag == "svg":
            self._svg += 1
        elif tag == "title" and not self._svg:
            self._in, self._buf = "title", []
            where("title")
        elif tag == "meta":
            name = a.get("name", "").lower()
            prop = a.get("property", "").lower()
            if prop.startswith("og:"):
                self.og.setdefault(prop, a.get("content", "").strip())
            if name == "description":
                self.desc = a.get("content", "").strip()
                where("description")
            elif name in ("robots", "googlebot"):
                self.robots.append(a.get("content", "").lower())
                where("robots")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canon.append(a.get("href", "").strip())
            where("canonical")
        elif tag == "link" and set(a.get("rel", "").lower().split()) & {"icon", "apple-touch-icon", "apple-touch-icon-precomposed"}:
            self.favicon = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img" and "alt" not in a:
            self.img_no_alt += 1
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
        elif tag == "script":
            ld = a.get("type", "").lower() == "application/ld+json"
            self.scripts += not ld
            self.next_assets |= a.get("src", "").startswith("/_next/")
            self._in, self._buf = ("jsonld" if ld else "script"), []
        elif tag in ("style", "noscript", "template"):
            self._skip += 1

    def handle_endtag(self, tag):
        # A DOM parser would move tags found after </head> back into the head; this tokenizer doesn't.
        self._body |= tag == "head"
        text = "".join(self._buf)
        if tag == "title" and self._in == "title":
            self.title = text.strip()
        elif tag == "script" and self._in == "jsonld":
            self.jsonld.append(text)
        elif tag == "script" and self._in == "script":
            self.js_robots |= bool(JS_ROBOTS.search(text))
        elif tag in ("style", "noscript", "template") and self._skip:
            self._skip -= 1
        elif tag == "svg" and self._svg:
            self._svg -= 1
        if tag in ("title", "script"):
            self._in = None

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)
        elif not self._skip:
            self.words += len(data.split())

    @property
    def noindex(self):
        return any("noindex" in r or r.strip() == "none" for r in self.robots)


def key(path):
    """One spelling per page: /about, /about/, /about.html and /about/index.html are the same."""
    p = unquote(path or "/")
    if p.endswith("/index.html"):
        p = p[:-10]
    elif p.endswith(".html"):
        p = p[:-5]
    return p.rstrip("/") or "/"


def url_of(rel):
    return "/" if rel == "index.html" else "/" + (rel[:-10] if rel.endswith("/index.html") else rel)


def read_seo_md(path):
    """```pages block: `site <url>`, `allow <rule> ...`, `ban <rule> ...`, `root <dir>`, `<path> index|noindex [notes]`."""
    out = {"site": None, "root": None, "allow": set(), "ban": set(), "pages": {}}
    if not path or not path.is_file():
        return out
    m = re.search(r"```pages\n(.*?)```", path.read_text(encoding="utf-8", errors="replace"), re.S)
    for line in (m.group(1).splitlines() if m else []):
        parts = line.split("#", 1)[0].split()
        if len(parts) < 2:
            continue
        if parts[0] in ("site", "root"):
            out[parts[0]] = parts[1]
        elif parts[0] in ("allow", "ban"):
            out[parts[0]].update(parts[1:])
        elif parts[0].startswith("/") and parts[1] in ("index", "noindex"):
            out["pages"][key(parts[0])] = (parts[0], parts[1])
    return out


def robots_has_group(text, agent):
    return any(agent.lower() in a for a, _ in robots_groups(text))


def robots_rules(text, agent="googlebot"):
    """Rules of the group that applies to agent: its own group if present, else `*`."""
    groups = robots_groups(text)
    for want in (agent.lower(), "*"):
        hit = [r for a, r in groups if want in a]
        if hit:
            return [rule for rs in hit for rule in rs]
    return []


def robots_groups(text):
    groups, agents, rules, last_was_rule = [], [], [], False
    for line in text.splitlines():
        field, _, value = line.split("#", 1)[0].partition(":")
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            if last_was_rule:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
            last_was_rule = False
        elif field in ("allow", "disallow") and agents:
            rules.append((field == "allow", value))
            last_was_rule = True
    groups.append((agents, rules))
    return groups


def blocked_by(rules, path):
    """The Disallow pattern that wins for path, or None. Longest match wins; Allow wins a tie."""
    best = None
    for allow, pat in rules:
        if not pat:
            continue
        end = pat.endswith("$")
        rx = "^" + re.escape(pat[:-1] if end else pat).replace(r"\*", ".*") + ("$" if end else "")
        if re.match(rx, path) and (best is None or len(pat) > len(best[1]) or (len(pat) == len(best[1]) and allow)):
            best = (allow, pat)
    return best[1] if best and not best[0] else None


def find_seo_md(start):
    for d in [start, *start.parents]:
        if (d / "SEO.md").is_file():
            return d / "SEO.md"
        if (d / ".git").exists():
            return None
    return None


def lint(root, seo_path=None, base=None):
    root = pathlib.Path(root).resolve()
    seo = read_seo_md(seo_path)
    base = base or seo["site"]
    host = urlsplit(base).netloc if base else None
    findings = []

    def add(file, rule, x=""):
        if rule in seo["allow"]:
            return
        sev, msg = RULES[rule]
        findings.append({"file": file, "rule": rule, "severity": "error" if rule in seo["ban"] else sev,
                         "message": msg.format(x=x)})

    pages = {}  # key -> (rel, url, Page)
    for f in sorted(root.rglob("*.htm*")):
        if f.suffix.lower() not in (".html", ".htm") or SKIP_DIRS & set(f.relative_to(root).parts):
            continue
        rel = f.relative_to(root).as_posix()
        p = Page()
        p.feed(f.read_text(encoding="utf-8", errors="replace"))
        p.close()
        pages[key(url_of(rel))] = (rel, url_of(rel), p)

    def exists(path):
        if key(path) in pages:
            return True
        target = root / unquote(path).lstrip("/")
        return target.is_file() or (target / "index.html").is_file()

    def local_path(href, page_url):
        """Path of an internal link, or None for an external or non-page link."""
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "sms:")):
            return None
        u = urlsplit(urljoin("http://site.invalid" + page_url, href))
        if u.scheme not in ("http", "https") or u.netloc not in ("site.invalid", host):
            return None
        return u.path or "/"

    rb = root / "robots.txt"
    robots_txt = rb.read_text(encoding="utf-8", errors="replace") if rb.is_file() else ""
    rules = robots_rules(robots_txt)
    for bot in AI_SEARCH_BOTS:  # only a group naming the bot counts; a blanket Disallow: / is reported per page
        if robots_has_group(robots_txt, bot) and blocked_by(robots_rules(robots_txt, bot), "/") and not blocked_by(rules, "/"):
            add("robots.txt", "robots-blocks-ai-search", bot)
    if robots_has_group(robots_txt, "google-extended") and blocked_by(robots_rules(robots_txt, "google-extended"), "/"):
        add("robots.txt", "robots-google-extended")
    if not blocked_by(rules, "/"):
        shared = {pat for allow, pat in robots_rules(robots_txt, "*") if pat and not allow}
        for agent in sorted({a for agents, _ in robots_groups(robots_txt) for a in agents if a != "*"}):
            own = robots_rules(robots_txt, agent)
            lost = sorted(p for p in shared if not blocked_by(own, p.replace("*", "x").rstrip("$")))
            if lost:
                add("robots.txt", "robots-group-drops-rules", f"{agent} group drops Disallow: {', '.join(lost)}")
    if any(p.next_assets for _, _, p in pages.values()) and blocked_by(rules, "/_next/static/chunks/app.js"):
        add("robots.txt", "robots-blocks-assets", "Disallow: " + blocked_by(rules, "/_next/static/chunks/app.js"))

    inbound = {}  # page key -> keys of other pages linking to it
    for k, (_, url, p) in pages.items():
        for h in p.links:
            lp = local_path(h, url)
            if lp and key(lp) != k:
                inbound.setdefault(key(lp), set()).add(k)

    # Sitemaps: robots.txt Sitemap lines, the usual names at the root, and the children of any sitemap index.
    queue = [urlsplit(m.strip()).path for m in re.findall(r"^\s*sitemap\s*:\s*(\S+)", robots_txt, re.I | re.M)]
    queue += ["/" + n for n in ("sitemap.xml", "sitemap_index.xml", "sitemap-index.xml") if (root / n).is_file()]
    queue = [(p, False) for p in queue]
    sitemap, read = {}, set()
    while queue:
        path, from_index = queue.pop(0)
        f = root / unquote(path).lstrip("/")
        if path in read or not f.is_file():
            continue
        read.add(path)
        name = path.lstrip("/")
        try:
            tree = ET.parse(f).getroot()
        except ET.ParseError as e:
            add(name, "sitemap-invalid", e)
            continue
        index = tree.tag.endswith("sitemapindex")
        if index and from_index:
            add(name, "sitemap-nested-index")
        entries, lastmods, extras, bad_lastmod, wrong_scheme = 0, [], False, None, None
        for entry in tree:
            fields = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in entry}
            extras |= "priority" in fields or "changefreq" in fields
            loc = fields.get("loc")
            if not loc:
                continue
            entries += 1
            if "lastmod" in fields:
                lastmods.append(fields["lastmod"])
                if not W3C_DATE.match(fields["lastmod"]) and not bad_lastmod:
                    bad_lastmod = fields["lastmod"]
            u = urlsplit(loc)
            if not (u.scheme and u.netloc):
                add(name, "sitemap-relative-loc", loc)
            elif base and u.scheme != urlsplit(base).scheme and u.netloc == host and not wrong_scheme:
                wrong_scheme = loc
                add(name, "sitemap-wrong-scheme", loc)
            if host and u.netloc and u.netloc != host:
                add(name, "sitemap-other-host", loc)
            elif index:
                queue.append((u.path, True))
            else:
                sitemap.setdefault(key(u.path), (u.path or "/", name))
        if entries > 50000 or f.stat().st_size > 50 * 1024 * 1024:
            add(name, "sitemap-too-big", f"{entries} URLs, {f.stat().st_size // (1024 * 1024)} MB")
        if extras:
            add(name, "sitemap-priority")
        if bad_lastmod:
            add(name, "sitemap-lastmod-format", bad_lastmod)
        same = max((lastmods.count(v) for v in set(lastmods)), default=0)
        if len(lastmods) >= 10 and same >= 0.9 * len(lastmods):
            add(name, "sitemap-same-lastmod", f"{same} of {len(lastmods)}")
    if pages and not read:
        add("sitemap.xml", "no-sitemap")
    for k, (path, name) in sitemap.items():
        if not exists(path):
            add(name, "sitemap-missing-page", path)

    seen_title, seen_desc = {}, {}
    for k, (rel, url, p) in pages.items():
        if not p.title:
            add(rel, "missing-title")
        if not p.desc:
            add(rel, "missing-description")
        if p.h1 != 1:
            add(rel, "h1-count", p.h1)
        if not p.lang:
            add(rel, "missing-lang")
        if p.img_no_alt:
            add(rel, "img-no-alt", p.img_no_alt)
        if p.js_robots:
            add(rel, "js-robots")
        if p.scripts and p.words < SHELL_WORDS:
            add(rel, "empty-shell", p.words)
        if not p.noindex:
            for value, seen, rule in ((p.title, seen_title, "duplicate-title"), (p.desc, seen_desc, "duplicate-description")):
                if value and value in seen:
                    add(rel, rule, seen[value])
                elif value:
                    seen[value] = rel
        if len(p.canon) > 1:
            add(rel, "multiple-canonical", len(p.canon))
        elif p.canon:
            u = urlsplit(urljoin("http://site.invalid" + url, p.canon[0]))
            if host and u.netloc not in ("site.invalid", host):
                add(rel, "canonical-other-host", u.netloc)
            elif not exists(u.path or "/"):
                add(rel, "canonical-missing", u.path or "/")
            elif key(u.path) != k:
                add(rel, "canonical-noindex" if p.noindex else "canonical-elsewhere", u.path)
                if k in sitemap:
                    add(rel, "sitemap-non-canonical", u.path)
        ignored = sorted({v.strip() for r in p.robots for v in r.split(",")} & {"noarchive", "nocache", "nositelinkssearchbox"})
        if ignored:
            add(rel, "robots-ignored-value", ", ".join(ignored))
        if not p.noindex:
            missing = [t for t in ("og:title", "og:type", "og:image", "og:url") if not p.og.get(t)]
            if missing:
                add(rel, "og-missing", ", ".join(missing))
            img = p.og.get("og:image")
            if img:
                iu = urlsplit(img)
                if iu.scheme not in ("http", "https") or not iu.netloc:
                    add(rel, "og-image-relative", img)
                elif iu.netloc == host and not exists(iu.path):
                    add(rel, "og-image-missing", iu.path)
                if not p.og.get("og:image:alt"):
                    add(rel, "og-image-no-alt")
            if p.og.get("og:url") and len(p.canon) == 1:
                ou, cu = (urlsplit(urljoin("http://site.invalid" + url, x)) for x in (p.og["og:url"], p.canon[0]))
                if (ou.netloc, key(ou.path), ou.query) != (cu.netloc, key(cu.path), cu.query):
                    add(rel, "og-url-mismatch", p.og["og:url"])
        if p.insecure and base and urlsplit(base).scheme == "https":
            add(rel, "mixed-content", p.insecure[0] + (f" and {len(p.insecure) - 1} more" if len(p.insecure) > 1 else ""))
        if k == "/" and not p.favicon:
            add(rel, "no-favicon")
        if "canonical" in p.in_body:
            add(rel, "canonical-in-body")
        if p.in_body - {"canonical"}:
            add(rel, "metadata-in-body", ", ".join(sorted(p.in_body - {"canonical"})))
        if not p.noindex and k != "/" and not inbound.get(k):
            add(rel, "orphan-page")
        hit = blocked_by(rules, url)
        decided = seo["pages"].get(k)
        if k in sitemap:
            if p.noindex:
                add(rel, "noindex-in-sitemap")
            if hit:
                add(rel, "robots-blocks-sitemap", "Disallow: " + hit)
        if hit and k not in sitemap:
            if decided and decided[1] == "index":
                add(rel, "robots-blocks-index", "Disallow: " + hit)
            elif p.noindex:
                add(rel, "robots-hides-noindex", "Disallow: " + hit)
            elif not decided:
                add(rel, "robots-blocks-page", "Disallow: " + hit)
        elif p.noindex and not hit:  # bots with their own group; a site-wide block is reported on robots.txt instead
            for bot in ("bingbot",) + AI_SEARCH_BOTS:
                own = robots_rules(robots_txt, bot) if robots_has_group(robots_txt, bot) else []
                if own and not blocked_by(own, "/") and blocked_by(own, url):
                    add(rel, "robots-hides-noindex", f"{bot}: Disallow: {blocked_by(own, url)}")
                    break
        site_named = False
        for raw in p.jsonld:
            try:
                data = json.loads(raw)
            except ValueError as e:
                add(rel, "jsonld-invalid", e)
                continue
            items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
            for item in items:
                if not isinstance(item, dict):
                    continue
                types = item.get("@type")
                if not types:
                    add(rel, "jsonld-no-type")
                types = types if isinstance(types, list) else [types]
                site_named |= "WebSite" in types and bool(item.get("name"))
                if "FAQPage" in types:
                    add(rel, "faq-markup")
                if "aggregateRating" in item or "review" in item or "Review" in types:
                    add(rel, "rating-markup", "aggregateRating" if "aggregateRating" in item else "review")
        if k == "/" and not p.noindex and not site_named:
            add(rel, "no-site-name")
        for path in sorted({lp for lp in (local_path(h, url) for h in p.links) if lp}):
            if not exists(path):
                add(rel, "broken-link", path)
        if seo_path and seo_path.is_file():
            decided = seo["pages"].get(k)
            if not decided:
                add(rel, "seo-md-undecided")
            elif decided[1] == "index" and p.noindex:
                add(rel, "seo-md-index", "index, but the page has noindex")
            elif decided[1] == "noindex" and not p.noindex:
                add(rel, "seo-md-index", "noindex, but the page doesn't set it")
    for k, (path, _) in seo["pages"].items():
        if k not in pages:
            add(seo_path.name if seo_path else "SEO.md", "seo-md-unknown", path)
    return pages, findings


def report(pages, findings, as_json=False):
    errors = sum(f["severity"] == "error" for f in findings)
    if as_json:
        print(json.dumps({"pages": len(pages), "errors": errors, "warnings": len(findings) - errors,
                          "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['file']}: {f['severity']} {f['rule']}: {f['message']}")
        print(f"seo_lint: {len(pages)} pages, {errors} errors, {len(findings) - errors} warnings")
    return errors


def hook():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    fp = pathlib.Path(str((data.get("tool_input") or {}).get("file_path", "")))
    if fp.suffix.lower() not in (".html", ".htm") or not fp.is_file():
        return 0
    seo_path = find_seo_md(fp.parent)
    if not seo_path:
        return 0  # only projects that chose seo-ultra get the hook
    seo = read_seo_md(seo_path)
    root = (seo_path.parent / seo["root"]).resolve() if seo["root"] else seo_path.parent.resolve()
    try:
        rel = fp.resolve().relative_to(root).as_posix()
    except ValueError:
        return 0
    _, findings = lint(root, seo_path)
    errs = [f for f in findings if f["file"] == rel and f["severity"] == "error"]
    if errs:
        print("seo_lint: " + "; ".join(f"{f['rule']}: {f['message']}" for f in errs), file=sys.stderr)
        return 2
    return 0


def main():
    if sys.argv[1:] == ["--hook"]:
        sys.exit(hook())
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("site", nargs="?", default=".", help="the folder the server serves (build output for frameworks)")
    ap.add_argument("--seo", help="path to SEO.md (default: nearest one above the site folder)")
    ap.add_argument("--base", help="the site's origin, e.g. https://example.com (default: SEO.md's site line)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    site = pathlib.Path(a.site)
    if not site.is_dir():
        ap.error(f"{site} is not a folder")
    seo_path = pathlib.Path(a.seo) if a.seo else find_seo_md(site.resolve())
    sys.exit(1 if report(*lint(site, seo_path, a.base), as_json=a.json) else 0)


if __name__ == "__main__":
    main()
