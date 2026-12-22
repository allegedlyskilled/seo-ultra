#!/usr/bin/env python3
"""Self-check for seo_lint.py: python3 test_seo_lint.py"""
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seo_lint as L

GOOD = """<!doctype html><html lang="en"><head><title>{t}</title>
<meta name="description" content="{t} description">
<link rel="canonical" href="https://example.com{u}"><link rel="icon" href="/logo.png">
<meta property="og:title" content="{t}"><meta property="og:type" content="website"><meta property="og:url" content="https://example.com{u}">
<meta property="og:image" content="https://example.com/logo.png"><meta property="og:image:alt" content="Logo">
<script type="application/ld+json">{{"@context": "https://schema.org", "@type": "WebSite", "name": "Example", "url": "https://example.com/"}}</script></head>
<body><h1>{t}</h1><p>{words}</p><a href="/">Home</a> <a href="/about/">About</a> <a href="mailto:a@b.c">Mail</a>
<a href="https://other.com/x">Out</a> <a href="/logo.png">Logo</a> <a href="#top">Top</a><img src="logo.png" alt=""></body></html>"""
WORDS = " ".join(["word"] * 40)

BAD = """<html><head><title></title><meta name="robots" content="noindex">
<link rel="canonical" href="/gone/"><link rel="canonical" href="/">
<script type="application/ld+json">{"@type": "FAQPage", "mainEntity": []}</script>
<script type="application/ld+json">{"@type": "LocalBusiness", "aggregateRating": {"ratingValue": 5}}</script>
<script type="application/ld+json">{oops}</script>
</head><body><h1>A</h1><h1>B</h1><img src="x.png"><a href="/missing">x</a><a href="../about">ok</a></body></html>"""

SHELL = """<!doctype html><html lang="en"><head><title>App</title><meta name="description" content="d"></head>
<body><div id="root"></div><script>document.querySelector('meta[name=robots]')?.remove()</script>
<script src="/app.js"></script></body></html>"""

ROBOTS = """User-agent: *
Disallow: /private/
Allow: /private/ok$

User-agent: Googlebot
Disallow: /bad/
Allow: /bad/fine
"""
SITEMAP = """<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://example.com/</loc></url><url><loc>https://example.com/bad/</loc></url>
<url><loc>https://example.com/about/</loc></url><url><loc>https://example.com/nope/</loc></url>
<url><loc>https://example.com/bad/fine</loc></url></urlset>"""
SEO_MD = """# SEO
```pages
site https://example.com
/          index   "home"
/about/    index
/bad/      index
/app/      index
/ghost/    noindex
```
"""

def rules_for(findings, file):
    return {f["rule"] for f in findings if f["file"] == file}

with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    (root / ".git").mkdir()
    (root / "SEO.md").write_text(SEO_MD)
    site = root / "site"
    for rel, html in {"index.html": GOOD.format(t="Home", u="/", words=WORDS),
                      "about/index.html": GOOD.format(t="About", u="/about/", words=WORDS),
                      "bad/index.html": BAD, "bad/fine.html": GOOD.format(t="About", u="/", words=WORDS),
                      "app/index.html": SHELL, "node_modules/x/index.html": BAD}.items():
        (site / rel).parent.mkdir(parents=True, exist_ok=True)
        (site / rel).write_text(html)
    (site / "logo.png").write_bytes(b"")
    (site / "robots.txt").write_text(ROBOTS)
    (site / "sitemap.xml").write_text(SITEMAP)

    seo = L.find_seo_md(site.resolve())
    assert seo == (root / "SEO.md").resolve(), seo
    pages, F = L.lint(site, seo)
    assert len(pages) == 5, pages.keys()  # node_modules skipped

    assert rules_for(F, "index.html") == set(), rules_for(F, "index.html")
    assert rules_for(F, "about/index.html") == set(), rules_for(F, "about/index.html")
    bad = rules_for(F, "bad/index.html")
    want = {"missing-title", "missing-description", "h1-count", "missing-lang", "img-no-alt", "multiple-canonical",
            "noindex-in-sitemap", "robots-blocks-sitemap", "jsonld-invalid", "faq-markup", "rating-markup",
            "broken-link", "seo-md-index"}
    assert bad == want, (bad - want, want - bad)
    links = [f["message"] for f in F if f["file"] == "bad/index.html" and f["rule"] == "broken-link"]
    assert links == ["internal link to /missing, which isn't in the site"], links  # ../about resolves to /about

    fine = rules_for(F, "bad/fine.html")  # Googlebot group allows it; copies the about title and points canonical home
    assert fine == {"duplicate-title", "duplicate-description", "canonical-elsewhere", "seo-md-undecided", "orphan-page", "sitemap-non-canonical"}, fine
    assert rules_for(F, "app/index.html") == {"empty-shell", "js-robots", "h1-count", "orphan-page", "og-missing"}, rules_for(F, "app/index.html")
    assert {f["message"] for f in F if f["rule"] == "sitemap-missing-page"} == {"sitemap.xml lists /nope/, which isn't in the site"}
    assert [f["message"] for f in F if f["rule"] == "seo-md-unknown"] == ["SEO.md lists /ghost/, which isn't in the site"]

    # robots: the Googlebot group replaces *, so /private/ isn't blocked for Google
    r = L.robots_rules(ROBOTS)
    assert L.blocked_by(r, "/bad/x") == "/bad/" and L.blocked_by(r, "/bad/fine") is None and L.blocked_by(r, "/private/") is None
    star = L.robots_rules("User-agent: *\nDisallow: /p/\nAllow: /p/ok$\nDisallow: /*.pdf$\n")
    assert L.blocked_by(star, "/p/ok") is None and L.blocked_by(star, "/p/ok2") == "/p/" and L.blocked_by(star, "/a/b.pdf") == "/*.pdf$"
    assert L.robots_rules("") == [] and L.blocked_by(L.robots_rules("User-agent: *\nDisallow:\n"), "/") is None

    # allow and ban in SEO.md
    (root / "SEO.md").write_text(SEO_MD.replace("site https", "allow faq-markup img-no-alt\nban empty-shell\nsite https"))
    _, F2 = L.lint(site, seo)
    assert "faq-markup" not in {f["rule"] for f in F2}
    assert [f["severity"] for f in F2 if f["rule"] == "empty-shell"] == ["error"]

    # no SEO.md: no SEO.md rules
    _, F3 = L.lint(site, None)
    assert not {f["rule"] for f in F3} & {"seo-md-undecided", "seo-md-unknown", "seo-md-index"}

    # canonical to another host only counts when the site's host is known
    _, F4 = L.lint(site, None, "https://www.example.org")
    assert "canonical-other-host" in rules_for(F4, "index.html")
    assert len([f for f in F4 if f["rule"] == "sitemap-other-host"]) == 5 and "noindex-in-sitemap" not in {f["rule"] for f in F4}

    assert L.key("/a/index.html") == L.key("/a/") == L.key("/a.html") == L.key("/a") == "/a" and L.key("") == "/"

# robots.txt against SEO.md with no sitemap involved, and a sitemap index found through robots.txt
with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    (root / ".git").mkdir()
    for rel, t in {"index.html": "Home", "a/index.html": "A", "b/index.html": "B", "c/index.html": "C"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(GOOD.format(t=t, u="/" + rel[:-10], words=WORDS).replace('<a href="/about/">About</a>', ""))
    (root / "b/index.html").write_text((root / "b/index.html").read_text().replace("<head>", '<head><meta name="robots" content="noindex">'))
    (root / "logo.png").write_bytes(b"")
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /\nSitemap: https://example.com/maps/index.xml\n")
    (root / "SEO.md").write_text("```pages\nsite https://example.com\n/ index\n/a/ index\n/b/ noindex\n```\n")
    _, F = L.lint(root, root / "SEO.md")
    assert rules_for(F, "a/index.html") == {"robots-blocks-index", "orphan-page"}, rules_for(F, "a/index.html")
    assert rules_for(F, "b/index.html") == {"robots-hides-noindex"}, rules_for(F, "b/index.html")
    assert rules_for(F, "c/index.html") == {"robots-blocks-page", "seo-md-undecided", "orphan-page"}, rules_for(F, "c/index.html")
    assert rules_for(F, "sitemap.xml") == {"no-sitemap"}  # the Sitemap line points at a file that isn't there

    (root / "maps").mkdir()
    (root / "maps/index.xml").write_text('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                         '<sitemap><loc>https://example.com/maps/pages.xml</loc></sitemap></sitemapindex>')
    (root / "maps/pages.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                         '<url><loc>https://example.com/a/</loc></url><url><loc>https://example.com/b/</loc></url>'
                                         '<url><loc>https://example.com/zz/</loc></url></urlset>')
    _, F = L.lint(root, root / "SEO.md")
    assert rules_for(F, "a/index.html") == {"robots-blocks-sitemap", "orphan-page"}, rules_for(F, "a/index.html")
    assert rules_for(F, "b/index.html") == {"noindex-in-sitemap", "robots-blocks-sitemap"}, rules_for(F, "b/index.html")
    assert rules_for(F, "maps/pages.xml") == {"sitemap-missing-page"} and not rules_for(F, "sitemap.xml")

# Next.js streamed metadata, an SVG title that isn't the page title, noindex plus canonical, site name, AI bot rules
STREAMED = """<!doctype html><html lang="en"><head><script src="/_next/static/chunks/app.js"></script></head>
<body><svg><title>icon</title></svg><h1>Event</h1><p>{words}</p><a href="/">Home</a>
<title>Event</title><meta name="description" content="d"><link rel="canonical" href="/e/"></body></html>"""
with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    (root / ".git").mkdir()
    (root / "logo.png").write_bytes(b"")
    (root / "index.html").write_text('<html lang="en"><head><title>Home</title><meta name="description" content="h"></head>'
                                     f'<body><h1>Home</h1><p>{WORDS}</p><a href="/e/">E</a> <a href="/old/">Old</a></body></html>')
    (root / "e").mkdir()
    (root / "e/index.html").write_text(STREAMED.format(words=WORDS))
    (root / "old").mkdir()
    (root / "old/index.html").write_text(GOOD.format(t="Old", u="/", words=WORDS).replace("<head>", '<head><meta name="robots" content="noindex">').replace('<a href="/about/">About</a>', ""))
    (root / "g").mkdir()
    (root / "g/index.html").write_text((root / "old/index.html").read_text())
    (root / "f").mkdir()  # between </head> and <body>: a DOM parser would move these back into the head
    (root / "f/index.html").write_text(GOOD.format(t="F", u="/f/", words=WORDS).replace("<title>F</title>", "")
                                       .replace("</head>", '</head><title>F</title>'))
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /_next/\n\nUser-agent: OAI-SearchBot\nUser-agent: GPTBot\n"
                                     "Disallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\n"
                                     "User-agent: bingbot\nDisallow: /_next/\nDisallow: /g/\n")
    _, F = L.lint(root)
    assert rules_for(F, "g/index.html") == {"canonical-noindex", "robots-hides-noindex"}, rules_for(F, "g/index.html")
    assert [f["message"] for f in F if f["file"] == "g/index.html" and f["rule"] == "robots-hides-noindex"][0].startswith("noindex, but robots.txt disallows it (bingbot: Disallow: /g/)")
    assert "metadata-in-body" in rules_for(F, "f/index.html"), rules_for(F, "f/index.html")
    assert rules_for(F, "e/index.html") == {"canonical-in-body", "metadata-in-body", "og-missing"}, rules_for(F, "e/index.html")
    assert [f["message"] for f in F if f["rule"] == "metadata-in-body"][0].startswith("description, title after </head>")
    assert rules_for(F, "old/index.html") == {"canonical-noindex"}, rules_for(F, "old/index.html")
    assert rules_for(F, "index.html") == {"no-site-name", "og-missing", "no-favicon"}, rules_for(F, "index.html")
    assert rules_for(F, "robots.txt") == {"robots-blocks-ai-search", "robots-google-extended", "robots-blocks-assets"}
    assert [f["message"] for f in F if f["rule"] == "robots-blocks-ai-search"] == [
        "robots.txt disallows OAI-SearchBot from the whole site, which keeps the site out of that engine's answers"]
    # a blanket Disallow: / is reported per page, not again per AI bot
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    assert not {"robots-blocks-ai-search", "robots-google-extended"} & {f["rule"] for f in L.lint(root)[1]}

# Open Graph and sitemap hygiene
with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    (root / ".git").mkdir()
    (root / "logo.png").write_bytes(b"")
    home = GOOD.format(t="Home", u="/", words=WORDS).replace('<a href="/about/">About</a>', '<a href="/a/">A</a> <a href="/b/">B</a>')
    (root / "index.html").write_text(home)
    pages = {"a": home.replace('content="https://example.com/logo.png"', 'content="/logo.png"').replace("<title>Home", "<title>A")
                      .replace('content="https://example.com/"', 'content="https://example.com/a/?ref=x"')
                      .replace('href="https://example.com/"', 'href="https://example.com/a/"').replace("Home description", "A description"),
             "b": home.replace("logo.png", "gone.png").replace('<meta property="og:image:alt" content="Logo">', "")
                      .replace('href="https://example.com/"', 'href="https://example.com/b/"').replace('content="https://example.com/"', 'content="https://example.com/b/"')
                      .replace("<title>Home", "<title>B").replace("Home description", "B description")
                      .replace("<head>", '<head><meta name="robots" content="noarchive, max-image-preview:large">')}
    for name, html in pages.items():
        (root / name).mkdir()
        (root / name / "index.html").write_text(html)
    urls = "".join(f"<url><loc>https://example.com/p{i}/</loc><lastmod>2026-11-28T10:00:00Z</lastmod><priority>0.5</priority></url>" for i in range(10))
    (root / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      '<url><loc>/a/</loc><lastmod>28/11/2026</lastmod></url>' + urls + "</urlset>")
    (root / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://example.com/index-a.xml\n")
    (root / "index-a.xml").write_text('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      '<sitemap><loc>https://example.com/index-b.xml</loc></sitemap></sitemapindex>')
    (root / "index-b.xml").write_text('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></sitemapindex>')
    _, F = L.lint(root, None, "https://example.com")
    assert {"og-image-relative", "og-url-mismatch"} <= rules_for(F, "a/index.html"), rules_for(F, "a/index.html")
    assert {"og-image-missing", "og-image-no-alt", "robots-ignored-value"} <= rules_for(F, "b/index.html"), rules_for(F, "b/index.html")
    assert [f["message"] for f in F if f["rule"] == "robots-ignored-value"] == ["robots meta has noarchive, which Google ignores"]
    assert not {"og-missing", "og-image-relative", "og-url-mismatch", "no-favicon"} & rules_for(F, "index.html")
    assert {"sitemap-relative-loc", "sitemap-lastmod-format", "sitemap-same-lastmod", "sitemap-priority"} <= rules_for(F, "sitemap.xml"), rules_for(F, "sitemap.xml")
    assert rules_for(F, "index-b.xml") == {"sitemap-nested-index"} and "sitemap-nested-index" not in rules_for(F, "index-a.xml")
    for good in ("2026", "2026-11", "2026-11-28", "2026-11-28T09:30Z", "2026-11-28T09:30:00+01:00", "2026-11-28T09:30:00.5Z"):
        assert L.W3C_DATE.match(good), good
    for bad in ("28/11/2026", "2026-11-28 09:30", "2026-11-28T09:30:00"):
        assert not L.W3C_DATE.match(bad), bad
    (root / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>http://example.com/</loc></url>'
                                      '<url><loc>http://example.com/a/</loc></url></urlset>')
    wrong = [f["message"] for f in L.lint(root, None, "https://example.com")[1] if f["rule"] == "sitemap-wrong-scheme"]
    assert len(wrong) == 1 and "http://example.com/" in wrong[0], wrong

with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    page = GOOD.format(t="Home", u="/", words=WORDS)
    (root / "index.html").write_text(page.replace('src="logo.png"', 'src="http://cdn.example/a.png" srcset="/b.png 1x, http://cdn.example/c.png 2x"'))
    (root / "robots.txt").write_text("User-agent: *\nDisallow: /admin/\nDisallow: /*?sort=\n\nUser-agent: GPTBot\nAllow: /\n\n"
                                     "User-agent: Bingbot\nDisallow: /admin/\nDisallow: /*?sort=\n\nUser-agent: ClaudeBot\nDisallow: /\n")
    _, F = L.lint(root, None, "https://example.com")
    assert [f["message"] for f in F if f["rule"] == "mixed-content"][0].startswith("loads http://cdn.example/a.png and 1 more"), F
    dropped = [f["message"] for f in F if f["rule"] == "robots-group-drops-rules"]
    assert len(dropped) == 1 and dropped[0].startswith("the gptbot group drops Disallow: /*?sort=, /admin/"), dropped
    assert "mixed-content" not in rules_for(L.lint(root, None, "http://example.com")[1], "index.html")
    (root / "index.html").write_text(page.replace('href="https://other.com/x"', 'href="http://other.com/x"'))
    assert "mixed-content" not in rules_for(L.lint(root, None, "https://example.com")[1], "index.html")

print("ok")
