"""Small, polite and explainable WhatsApp contact-path detector."""

import html
import re
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "Mozilla/5.0 (compatible; whatsapp-detect/0.1)"
TIMEOUT_SECONDS = 15
MIN_READABLE_CHARS = 500
MAX_JS_BUNDLES = 20

_WA_URL = re.compile(
    r"(?:(?:https?:)?//(?:www\.)?(?:wa\.me|api\.whatsapp\.com|"
    r"web\.whatsapp\.com|wa\.link)|whatsapp://)[^\s\"'<>\\`]{0,150}", re.I
)
_WIDGET = re.compile(
    r"wati\.io|interakt\.ai|aisensy|getbutton\.io|elfsight[-\w/\.]*whatsapp|"
    r"whatsapp[-_]?chat[-_]?widget|wa[-_]?widget|joinchat|gallabox|doubletick|"
    r"waboxapp|\bchaty\b|jivo_channel|click\W*to\W*chat", re.I
)
_NUMBER_CONFIG = re.compile(
    r"(?:phone|mobile|whatsapp|number)[\w_%-]*[\"']?(?:%22)?\s*[:=]\s*[\"']?"
    r"\+?(\d[\d\s\-()]{6,18}\d)", re.I
)
_LABELS = [re.compile(p, re.I) for p in (
    r"whatsapp[^0-9a-z]{0,12}(\+?\d[\d\s\-().]{6,18}\d)",
    r"(\+?\d[\d\s\-().]{6,18}\d)[^0-9a-z:|]{0,12}whatsapp",
)]
_BLOCKED = re.compile(
    r"just a moment|cf-browser-verification|checking your browser|access denied|"
    r"not acceptable|attention required|enable javascript and cookies|are you a robot|"
    r"captcha|request blocked|forbidden", re.I
)
_CONTACT_HREF = re.compile(r'href=["\']([^"\']*contact[^"\']*)["\']', re.I)
_ASSET = re.compile(r"\.(css|js|mjs|png|jpe?g|gif|svg|webp|ico|woff2?|ttf|mp4|pdf)([?#]|$)", re.I)
_SCRIPT_SRC = re.compile(r'<script[^>]+src=["\']([^"\']+)["\']', re.I)
_SCRIPT_STYLE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1>", re.I | re.S)
_TAGS = re.compile(r"<[^>]+>")


def fetch_page(url):
    """Fetch at most one bounded HTML response and return a small record."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(600_000).decode("utf-8", "replace")
            return {"url": url, "status": getattr(response, "status", 200), "text": body, "error": None}
    except urllib.error.HTTPError as error:
        return {"url": url, "status": error.code, "text": "", "error": f"HTTP {error.code}"}
    except Exception as error:  # network, TLS and timeout failures are unclear, not negative
        return {"url": url, "status": None, "text": "", "error": type(error).__name__}


def visible_text(page_html):
    return _TAGS.sub(" ", _SCRIPT_STYLE.sub(" ", page_html or ""))


def _digits_ok(value, minimum=8, maximum=15):
    digits = re.sub(r"\D", "", value or "")
    return digits if minimum <= len(digits) <= maximum else None


def wa_href_kind(url):
    """Return ``contact`` for a phone-bearing chat URL, otherwise ``None``."""
    value = html.unescape(url).strip()
    if value.startswith("//"):
        value = "https:" + value
    parsed = urllib.parse.urlparse(value)
    query = {key.lower(): val for key, val in urllib.parse.parse_qs(parsed.query).items()}
    if value.lower().startswith("whatsapp://"):
        return "contact" if _digits_ok("".join(query.get("phone", []))) else None
    host = parsed.netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    if host in {"wa.me", "api.whatsapp.com", "web.whatsapp.com"}:
        return "contact" if (_digits_ok(parsed.path) or _digits_ok("".join(query.get("phone", [])))) else None
    if host == "wa.link" and parsed.path.strip("/") and "text" not in query:
        return "contact"
    return None


def _widget_with_number(page_html):
    widget = _WIDGET.search(page_html)
    if not widget:
        return None
    number = _NUMBER_CONFIG.search(urllib.parse.unquote(page_html))
    if not number or not _digits_ok(number.group(1)):
        return None
    return f"widget: {widget.group(0)} configured with number " + re.sub(r"[^0-9]", "", number.group(1))


def page_state(page):
    if page["status"] != 200 or not page["text"] or _BLOCKED.search(page["text"][:8000]):
        return "blocked"
    if len(visible_text(page["text"]).strip()) < MIN_READABLE_CHARS:
        return "thin"
    return "ok"


def scan_page(page):
    """Return explainable evidence found in one fetched page."""
    page_html, evidence = page["text"], []
    for url in sorted({match.group(0) for match in _WA_URL.finditer(page_html)}):
        if wa_href_kind(url) == "contact":
            evidence.append(f"link: {url} ({page['url']})")
    widget = _widget_with_number(page_html)
    if widget:
        evidence.append(f"{widget} ({page['url']})")
    for pattern in _LABELS:
        for match in pattern.finditer(visible_text(page_html)):
            if _digits_ok(match.group(1)):
                number = re.sub(r"[^0-9]", "", match.group(1))
                evidence.append(f"whatsapp-labelled number {number} in visible text ({page['url']})")
                break
    return evidence


def _same_origin_js(page, site_url):
    site_host = urllib.parse.urlparse(site_url).netloc.lower()
    for source in _SCRIPT_SRC.findall(page["text"]):
        url = urllib.parse.urljoin(page["url"], source)
        if urllib.parse.urlparse(url).netloc.lower() == site_host:
            yield url


def _contact_url(page_html, base_url):
    for match in _CONTACT_HREF.finditer(page_html or ""):
        if not _ASSET.search(match.group(1)):
            return urllib.parse.urljoin(base_url, match.group(1))
    return None


def detect(site_url, contact_url=None, fetcher=None):
    """Return ``yes``, ``no`` or ``unclear`` plus evidence and page states."""
    fetch = fetcher or fetch_page
    if not site_url or (not site_url.startswith("http") and fetcher is None):
        return {"status": "unclear", "evidence": ["no fetchable site URL"], "pages": {}}
    home = fetch(site_url)
    pages = {home["url"]: {"state": page_state(home), "error": home["error"]}}
    evidence = scan_page(home)
    contact_url = contact_url if contact_url is not None else _contact_url(home["text"], site_url)
    contact = fetch(contact_url) if contact_url else None
    if contact:
        pages[contact["url"]] = {"state": page_state(contact), "error": contact["error"]}
        evidence.extend(scan_page(contact))
    js_read, seen = 0, set()
    if not evidence:
        for page in (home, contact):
            if not page:
                continue
            for url in _same_origin_js(page, site_url):
                if url in seen or js_read >= MAX_JS_BUNDLES:
                    continue
                seen.add(url)
                js_read += 1
                bundle = fetch(url)
                if bundle["status"] == 200:
                    evidence.extend(
                        f"link: {match.group(0)} in JS bundle ({url})"
                        for match in _WA_URL.finditer(bundle["text"])
                        if wa_href_kind(match.group(0)) == "contact"
                    )
            if evidence:
                break
    if evidence:
        return {"status": "yes", "evidence": sorted(set(evidence)), "pages": pages}
    states = [entry["state"] for entry in pages.values()]
    if states and all(state == "ok" for state in states):
        return {"status": "no", "evidence": [
            f"{len(states)} page(s) read (>=500 chars each), {js_read} same-origin JS bundle(s) scanned, "
            "no chat link, widget or labelled number found"
        ], "pages": pages}
    details = {url: entry["state"] + (":" + str(entry["error"]) if entry["error"] else "") for url, entry in pages.items()}
    return {"status": "unclear", "evidence": [f"could not fully read the site: {details}"], "pages": pages}
