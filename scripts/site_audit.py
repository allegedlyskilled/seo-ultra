#!/usr/bin/env python3
"""Audit a live site the way a crawler meets it: redirects, status codes, headers,
robots.txt, the sitemap and each page's HTML as served.

Fetches the home page plus up to --pages URLs from the sitemap, saves the HTML
under --out, runs seo_lint.py on those copies, and checks what files can't show:
response headers, redirect chains, a made-up URL's status, links and og:image
over HTTP, files that block the first paint, and what other bots are sent.
Read-only: it sends GET requests and changes nothing.

Usage:
  site_audit.py URL [--pages 20] [--out checks/audit] [--json]

Exit status: 0 no High findings, 1 High findings, 2 the site couldn't be fetched.
Standard library only.
"""
import argparse, concurrent.futures as cf, gzip, json, pathlib, re, secrets, sys, time, zlib
import urllib.error, urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seo_lint as L

AGENTS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "OAI-SearchBot": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
}
TIMEOUT = 15
# Lint rules that need the whole site on disk; the audit checks these over HTTP instead.
FILE_ONLY = {"broken-link", "canonical-missing", "og-image-missing", "sitemap-missing-page", "orphan-page",
             "seo-md-index", "seo-md-undecided", "seo-md-unknown", "no-sitemap"}
LOW = {"no-favicon", "og-image-no-alt", "sitemap-priority", "robots-ignored-value", "sitemap-same-lastmod",
       "sitemap-lastmod-format", "img-no-alt", "duplicate-description", "missing-lang", "jsonld-no-type"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url, agent="Googlebot"):
    """One GET without following redirects: (status, headers, body bytes, seconds)."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENTS.get(agent, agent), "Accept-Encoding": "gzip, deflate",
                                               "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
    start = time.monotonic()
    try:
        r = OPENER.open(req, timeout=TIMEOUT)
    except urllib.error.HTTPError as e:
        r = e
    except (urllib.error.URLError, OSError) as e:
        return None, {}, str(getattr(e, "reason", e)).encode(), time.monotonic() - start
    with r:
        body = r.read(5 * 1024 * 1024)
        headers = {k.lower(): v for k, v in r.headers.items()}
    enc = headers.get("content-encoding", "")
    try:
        body = gzip.decompress(body) if enc == "gzip" else zlib.decompress(body) if enc == "deflate" else body
    except (OSError, zlib.error):
        pass
    return r.status if hasattr(r, "status") else r.code, headers, body, time.monotonic() - start


def follow(url, agent="Googlebot", hops=10):
    """Follow redirects by hand: [(url, status)], final headers, final body."""
    chain = []
    for _ in range(hops + 1):
        status, headers, body, _ = fetch(url, agent)
        chain.append((url, status))
        if status in (301, 302, 303, 307, 308) and headers.get("location"):
            url = urljoin(url, headers["location"])
            continue
        return chain, headers, body
    return chain, headers, body


class Head(HTMLParser):
    """Files the browser must load before the first paint: classic scripts and stylesheets in <head>."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocking, self._body = [], False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "body":
            self._body = True
        if self._body:
            return
        if tag == "script" and a.get("src") and not ({"async", "defer", "nomodule"} & a.keys()) and a.get("type", "").lower() != "module":
            self.blocking.append(("script", a["src"]))
        elif tag == "link" and "stylesheet" in a.get("rel", "").lower().split() and a.get("media", "all") in ("", "all", "screen"):
            self.blocking.append(("stylesheet", a.get("href", "")))


def save(root, path, body):
    rel = path.strip("/")
    target = root / (rel if rel.endswith((".xml", ".txt")) else (rel + "/index.html" if rel else "index.html"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return target.relative_to(root).as_posix()


def audit(url, pages=20, out="checks/audit"):
    findings, metrics = [], {}

    def add(severity, category, title, evidence, where=""):
        findings.append({"severity": severity, "category": category, "title": title, "evidence": evidence, "url": where})

    if "://" not in url:
        url = "https://" + url
    chain, headers, body = follow(url)
    final, status = chain[-1]
    if status is None:
        return {"error": f"couldn't fetch {url}: {body.decode(errors='replace')}"}
    parts = urlsplit(final)
    origin = f"{parts.scheme}://{parts.netloc}"
    host = parts.hostname or ""
    metrics.update(origin=origin, home_status=status)
    if status != 200:
        add("High", "Search", "Home page doesn't return 200", f"{final} answered {status}", final)

    # Every spelling of the origin should reach it in one permanent hop.
    variants = set()
    if not re.fullmatch(r"[\d.]+|localhost|\[.*\]", host):
        bare = host[4:] if host.startswith("www.") else host
        variants = {f"{s}://{h}/" for s in ("http", "https") for h in (bare, "www." + bare)} - {origin + "/"}
    with cf.ThreadPoolExecutor(6) as pool:
        chains = dict(zip(variants, pool.map(lambda v: follow(v)[0], variants)))
    for v, c in sorted(chains.items()):
        end, code = c[-1]
        if code is None:
            continue
        if code != 200 or urlsplit(end).netloc != parts.netloc:
            add("Medium", "Search", "Another spelling of the site doesn't reach it", f"{v} ends at {end} ({code})", v)
        elif len(c) > 3:
            add("Medium", "Search", "Long redirect chain", f"{v} takes {len(c) - 1} hops", v)
        if any(s in (302, 303, 307) for _, s in c[:-1]):
            add("Medium", "Search", "Temporary redirect where a permanent one belongs",
                " -> ".join(f"{u} ({s})" for u, s in c), v)
    if parts.scheme != "https":
        add("High", "Security", "Site isn't served over HTTPS", f"final URL is {final}", final)

    # Headers on the home page.
    h = headers
    csp = h.get("content-security-policy", "")
    if parts.scheme == "https" and "strict-transport-security" not in h:
        add("Low", "Security", "No Strict-Transport-Security header", "browsers may try http:// first", final)
    if not csp:
        add("Medium", "Security", "No enforced Content-Security-Policy",
            "report-only policy present" if "content-security-policy-report-only" in h else "header missing", final)
    if h.get("x-content-type-options", "").lower() != "nosniff":
        add("Medium", "Security", "X-Content-Type-Options: nosniff missing", "header missing", final)
    if "frame-ancestors" not in csp and "x-frame-options" not in h:
        add("Medium", "Security", "No clickjacking protection", "no X-Frame-Options and no frame-ancestors in an enforced CSP", final)
    if "noindex" in h.get("x-robots-tag", "").lower() or h.get("x-robots-tag", "").lower().strip() == "none":
        add("High", "Search", "X-Robots-Tag keeps the page out of Search", f"x-robots-tag: {h['x-robots-tag']}", final)
    if len(body) > 2048 and not h.get("content-encoding"):
        add("Medium", "Speed", "HTML isn't compressed", f"{len(body)} bytes sent with no Content-Encoding", final)

    # robots.txt and the sitemap.
    root = pathlib.Path(out) / host.replace(":", "_")
    root.mkdir(parents=True, exist_ok=True)
    rs, _, robots, _ = fetch(origin + "/robots.txt")
    robots_txt = robots.decode("utf-8", "replace") if rs == 200 else ""
    if rs == 200:
        save(root, "/robots.txt", robots)
    elif rs and rs >= 500:
        add("High", "Search", "robots.txt returns a server error", f"/robots.txt answered {rs}; Google may stop crawling the site", origin + "/robots.txt")
    locs, maps = [], [m.strip() for m in re.findall(r"^\s*sitemap\s*:\s*(\S+)", robots_txt, re.I | re.M)] or [origin + "/sitemap.xml"]
    seen_maps = set()
    while maps and len(seen_maps) < 10:
        m = maps.pop(0)
        if m in seen_maps:
            continue
        seen_maps.add(m)
        ms, _, xml, _ = fetch(m)
        if ms != 200:
            add("Medium", "Search", "Sitemap can't be fetched", f"{m} answered {ms}", m)
            continue
        if urlsplit(m).netloc == parts.netloc:
            save(root, urlsplit(m).path, xml)
        try:
            tree = ET.fromstring(xml)
        except ET.ParseError:
            continue  # the lint reports it from the saved copy
        for loc in tree.iter():
            if loc.tag.endswith("loc") and loc.text:
                (maps if tree.tag.endswith("sitemapindex") else locs).append(loc.text.strip())
    metrics["sitemap_urls"] = len(locs)

    # The pages, as Googlebot gets them.
    targets = [final] + [u for u in dict.fromkeys(locs) if urlsplit(u).netloc == parts.netloc and u.rstrip("/") != final.rstrip("/")][:pages]
    with cf.ThreadPoolExecutor(6) as pool:
        got = dict(zip(targets, pool.map(lambda u: (fetch(u), u), targets)))
    saved = {}
    for u, ((code, hdrs, html, secs), _) in got.items():
        if u == final:
            metrics["home_response_seconds"] = round(secs, 2)
        if code != 200:
            add("High", "Search", "Sitemap lists a URL that isn't 200", f"{u} answered {code}", u)
            continue
        if "noindex" in hdrs.get("x-robots-tag", "").lower() and u != final:
            add("High", "Search", "X-Robots-Tag keeps a sitemap page out of Search", f"x-robots-tag: {hdrs['x-robots-tag']}", u)
        saved[save(root, urlsplit(u).path, html)] = (u, html)
    metrics["pages_fetched"] = len(saved)

    _, lint_findings = L.lint(root, None, origin)
    for f in lint_findings:
        if f["rule"] in FILE_ONLY:
            continue
        where = saved.get(f["file"], (origin + "/" + f["file"],))[0]
        sev = "High" if f["severity"] == "error" else "Low" if f["rule"] in LOW else "Medium"
        cat = "Security" if f["rule"] == "mixed-content" else "Search"
        add(sev, cat, f["rule"], f["message"], where)

    # Links, og:image and blocking files, over HTTP.
    links, images, blocking = set(), {}, {}
    for rel, (u, html) in saved.items():
        p = L.Page()
        p.feed(html.decode("utf-8", "replace"))
        for href in p.links:
            t = urljoin(u, href)
            if urlsplit(t).netloc == parts.netloc and urlsplit(t).scheme in ("http", "https"):
                links.add(urlunsplit(urlsplit(t)._replace(fragment="")))
        if p.og.get("og:image"):
            images[urljoin(u, p.og["og:image"])] = u
        hp = Head()
        hp.feed(html.decode("utf-8", "replace"))
        for kind, src in hp.blocking:
            blocking.setdefault((kind, urljoin(u, src)), u)
    checks = sorted(links - set(got))[:60] + sorted(images)
    with cf.ThreadPoolExecutor(8) as pool:
        results = dict(zip(checks, pool.map(lambda u: follow(u, hops=5), checks)))
    for u, (c, hdrs, _) in results.items():
        code = c[-1][1]
        if u in images:
            if code != 200 or not hdrs.get("content-type", "").startswith("image/"):
                add("High", "Search", "og:image doesn't return an image", f"{u} answered {code} {hdrs.get('content-type', '')}", images[u])
        elif code and code >= 400:
            add("High", "Search", "Broken internal link", f"{u} answered {code}", u)
        elif len(c) > 2:
            add("Low", "Search", "Internal link goes through redirects", f"{u} takes {len(c) - 1} hops", u)
    third = [s for k, s in blocking if urlsplit(s).netloc != parts.netloc]
    scripts = [s for k, s in blocking if k == "script"]
    sheets = [s for k, s in blocking if k == "stylesheet"]
    sizes = {}
    with cf.ThreadPoolExecutor(6) as pool:
        for s, r in zip(sheets, pool.map(fetch, sheets)):
            sizes[s] = len(r[2]) if r[0] == 200 else 0
    if scripts:
        add("Medium", "Speed", "Scripts block the first paint", f"{len(scripts)} script(s) in <head> without async or defer: {scripts[0]}", final)
    if third:
        add("Medium", "Speed", "Third-party files block the first paint", ", ".join(third[:3]), final)
    if len(sheets) > 2 or sum(sizes.values()) > 50_000:
        add("Low", "Speed", "Several or large stylesheets block the first paint",
            f"{len(sheets)} stylesheet(s), {sum(sizes.values()) // 1024} KB uncompressed", final)

    # A made-up URL must not answer 200.
    probe = f"{origin}/seo-ultra-audit-{secrets.token_hex(4)}"
    ps = follow(probe)[0][-1][1]
    metrics["missing_url_status"] = ps
    if ps == 200:
        add("High", "Search", "Missing pages answer 200 (soft 404)", f"{probe} answered 200", probe)
    elif ps and ps not in (404, 410):
        add("Medium", "Search", "Missing pages don't answer 404", f"{probe} ended with {ps}", probe)

    # Other bots should get the same head as Googlebot.
    with cf.ThreadPoolExecutor(3) as pool:
        others = dict(zip([a for a in AGENTS if a != "Googlebot"], pool.map(lambda a: fetch(final, a), [a for a in AGENTS if a != "Googlebot"])))
    base_page = L.Page()
    base_page.feed(body.decode("utf-8", "replace"))
    for agent, (code, _, html, _) in others.items():
        p = L.Page()
        p.feed(html.decode("utf-8", "replace"))
        if code != status:
            add("High", "Search", f"{agent} gets a different status", f"{code} instead of {status}", final)
        elif (p.robots, p.canon) != (base_page.robots, base_page.canon):
            add("High", "Search", f"{agent} gets different robots or canonical tags", f"robots {p.robots} canonical {p.canon}", final)
        elif base_page.words >= L.SHELL_WORDS and p.words < L.SHELL_WORDS:
            add("High", "Search", f"{agent} gets a near-empty page", f"{p.words} words of text", final)

    order = {"High": 0, "Medium": 1, "Low": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["category"], f["title"]))
    return {"url": url, "metrics": metrics, "saved_to": str(root), "findings": findings}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("url")
    ap.add_argument("--pages", type=int, default=20, help="sitemap URLs to fetch besides the home page")
    ap.add_argument("--out", default="checks/audit", help="where to save the fetched copies")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    result = audit(a.url, a.pages, a.out)
    if "error" in result:
        print(result["error"], file=sys.stderr)
        sys.exit(2)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for f in result["findings"]:
            print(f"{f['severity']:6} {f['category']:8} {f['title']}: {f['evidence']}")
        print("metrics:", json.dumps(result["metrics"]))
    sys.exit(1 if any(f["severity"] == "High" for f in result["findings"]) else 0)


if __name__ == "__main__":
    main()
