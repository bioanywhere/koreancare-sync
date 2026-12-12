"""Polite, cached HTTP for the directory connectors (standard library only).

- One identified user agent; robots.txt is honoured per host.
- A minimum delay between requests to the same host.
- Every response body is cached on disk by URL, so re-runs, parser changes and tests cost no requests.
- Redirects to another domain are refused (some directories link to compromised sites).
- No captcha solving and no bot-protection workarounds: a 403/429 or a challenge page is reported as blocked.
"""
import hashlib, json, os, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser

UA = "KoreanCareDirectoryBot/0.1 (+https://koreancare.ai; directory partners)"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("KC_DIR_CACHE", os.path.join(HERE, "cache"))


class Blocked(Exception):
    """The site refused us (status, challenge or robots). Not retried, never worked around."""


class _NoCrossDomain(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        a = urllib.parse.urlsplit(req.full_url).hostname or ""
        b = urllib.parse.urlsplit(newurl).hostname or ""
        if _site(a) != _site(b):
            raise Blocked(f"redirect to another domain refused: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _site(host):
    parts = host.lower().split(".")
    return ".".join(parts[-3:]) if parts[-2:-1] in (["com"], ["org"], ["edu"], ["gov"]) else ".".join(parts[-2:])


_opener = urllib.request.build_opener(_NoCrossDomain)
_last = {}
_robots = {}


def cache_path(url):
    h = hashlib.sha256(url.encode()).hexdigest()
    host = urllib.parse.urlsplit(url).hostname or "x"
    return os.path.join(CACHE, host, h[:2], h + ".json")


def _allowed(url):
    p = urllib.parse.urlsplit(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            body = _raw(base + "/robots.txt", delay=1.0)[1]
            rp.parse(body.splitlines())
        except Exception:
            rp.parse([])  # unreachable robots.txt: treated as no rules
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def _raw(url, delay):
    host = urllib.parse.urlsplit(url).hostname
    wait = _last.get(host, 0) + delay - time.time()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-CO,es;q=0.9"})
    try:
        with _opener.open(req, timeout=30) as r:
            body = r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        status, body = e.code, ""
    finally:
        _last[host] = time.time()
    return status, body


def get(url, *, delay=2.0, max_age_days=None, refresh=False):
    """Return (body, meta). meta = {url, status, fetched_at, from_cache}.

    max_age_days=None means a cached copy is always good (incremental runs pass a number)."""
    path = cache_path(url)
    if not refresh and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            c = json.load(f)
        age = (time.time() - c["fetched_at"]) / 86400
        if max_age_days is None or age <= max_age_days:
            return c["body"], {"url": url, "status": c["status"], "fetched_at": c["fetched_at"], "from_cache": True}
    if not _allowed(url):
        raise Blocked(f"robots.txt disallows {url}")
    status, body = _raw(url, delay)
    if status in (401, 403, 429) or "cf-challenge" in body[:5000] or "captcha" in body[:3000].lower():
        raise Blocked(f"HTTP {status} or challenge page at {url}")
    c = {"url": url, "status": status, "fetched_at": time.time(), "body": body if status == 200 else ""}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False)
    return c["body"], {"url": url, "status": status, "fetched_at": c["fetched_at"], "from_cache": False}
