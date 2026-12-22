#!/usr/bin/env python3
"""Self-check for site_audit.py against a local server: python3 test_site_audit.py"""
import http.server, pathlib, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import site_audit as A

GOOD = """<!doctype html><html lang="en"><head><title>{t}</title><meta name="description" content="{t} page">
<link rel="canonical" href="{o}{p}"><link rel="icon" href="/icon.png">
<meta property="og:title" content="{t}"><meta property="og:type" content="website"><meta property="og:url" content="{o}{p}">
<meta property="og:image" content="{o}/og.png"><meta property="og:image:alt" content="Logo">
<script type="application/ld+json">{{"@type": "WebSite", "name": "Example", "url": "{o}/"}}</script>
<script src="/app.js" defer></script><script src="/legacy.js" nomodule></script>
</head><body><h1>{t}</h1><p>{w}</p><a href="/">Home</a> <a href="/about/">About</a></body></html>"""
WORDS = " ".join(["word"] * 40)
HEADERS = {"Content-Security-Policy": "frame-ancestors 'none'", "X-Content-Type-Options": "nosniff"}


def site(o, bad):
    page = lambda t, p: GOOD.format(t=t, o=o, p=p, w=WORDS).encode()
    routes = {
        "/": (200, page("Home", "/")),
        "/about/": (200, page("About", "/about/")),
        "/news/post/": (200, page("Post", "/news/post/")),
        "/robots.txt": (200, f"User-agent: *\nAllow: /\nSitemap: {o}/sitemap.xml\n".encode()),
        "/sitemap.xml": (200, f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{o}/</loc></url>'
                              f'<url><loc>{o}/about/</loc></url><url><loc>{o}/news/post/</loc></url>'
                              f'{"<url><loc>" + o + "/gone/</loc></url><url><loc>" + o + "/moved/</loc></url>" if bad else ""}</urlset>'.encode()),
        "/og.png": (200, b"\x89PNG"),
    }
    if bad:
        routes["/moved/"] = (308, b"")  # a cached redirect that lost its Location
        routes["/"] = (200, routes["/"][1].replace(b"</head>", b'<script src="/block.js"></script><link rel="stylesheet" href="https://fonts.example/a.css"></head>')
                       .replace(b'<a href="/about/">', b'<a href="/missing/">'))
    return routes


class Handler(http.server.BaseHTTPRequestHandler):
    routes, bad, seen = {}, False, set()

    def do_GET(self):
        path = self.path.split("?")[0]
        soft = self.bad and path.startswith("/seo-ultra-audit-")
        code, body = self.routes.get(path, (200 if soft else 404, b"<html><body>Not found</body></html>"))
        if self.bad and path.startswith("/news/seo-ultra-audit-"):  # renders on first request, cached 404 after
            code = 404 if path in self.seen else 200
            self.seen.add(path)
        markdown = self.bad and path == "/" and "OAI-SearchBot" in self.headers.get("User-Agent", "") and self.headers.get("Accept") == "*/*"
        if "bingbot" in self.headers.get("User-Agent", "") and self.bad and path == "/":
            body = body.replace(b'<link rel="canonical"', b'<meta name="robots" content="noindex"><link rel="canonical"')
        self.send_response(code)
        self.send_header("Content-Type", "image/png" if path.endswith(".png") else "text/markdown" if markdown else "text/html")
        for k, v in ({} if self.bad else HEADERS).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def run(bad):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    Handler.routes, Handler.bad = site(origin, bad), bad
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as d:
            return A.audit(origin + "/", out=d)
    finally:
        server.shutdown()


good = run(False)
titles = {f["title"] for f in good["findings"]}
assert titles == {"Site isn't served over HTTPS"}, good["findings"]
assert good["metrics"]["missing_url_status"] == 404 and good["metrics"]["pages_fetched"] == 3, good["metrics"]
assert {r["accept"] for r in good["metrics"]["bot_requests"]} == set(A.ACCEPTS.values()), good["metrics"]["bot_requests"]

bad = run(True)
titles = {f["title"] for f in bad["findings"]}
for want in ("Missing pages answer 200 (soft 404)", "No enforced Content-Security-Policy", "X-Content-Type-Options: nosniff missing",
             "No clickjacking protection", "Scripts block the first paint", "Third-party files block the first paint",
             "bingbot gets different robots or canonical tags", "Status changes between requests",
             "Redirect with no Location header", "OAI-SearchBot gets a different format"):
    assert want in titles, (want, titles)
assert {"Broken internal link", "Sitemap lists a URL that isn't 200"} <= titles, titles
flip = [f for f in bad["findings"] if f["title"] == "Status changes between requests"]
assert len(flip) == 1 and "/news/" in flip[0]["url"] and flip[0]["evidence"].endswith("answered 200, then 404"), flip
assert all(f["severity"] in ("High", "Medium", "Low") and f["evidence"] for f in bad["findings"])
assert [f["severity"] for f in bad["findings"]] == sorted((f["severity"] for f in bad["findings"]), key=["High", "Medium", "Low"].index)
print("ok")
