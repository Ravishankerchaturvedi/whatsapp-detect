from whatsapp_detect.detector import detect, page_state, wa_href_kind


def page(url, text, status=200, error=None):
    return {"url": url, "text": text, "status": status, "error": error}


LONG = "<p>" + ("Useful public information about this service. " * 20) + "</p>"


def test_contact_and_share_links_are_distinguished():
    phone = "9" * 12
    assert wa_href_kind("https://wa.me/" + phone) == "contact"
    assert wa_href_kind("https://api.whatsapp.com/send?text=hello") is None
    assert wa_href_kind("whatsapp://send?phone=" + phone) == "contact"


def test_detects_page_link():
    html = LONG + '<a href="https://wa.me/' + ("9" * 12) + '">Message</a>'
    result = detect("https://example.test", fetcher=lambda url: page(url, html))
    assert result["status"] == "yes"
    assert result["evidence"]


def test_reports_no_for_readable_page_without_contact_path():
    result = detect("https://example.test", fetcher=lambda url: page(url, LONG))
    assert result["status"] == "no"
    assert "same-origin JS" in result["evidence"][0]


def test_reports_unclear_for_thin_or_blocked_pages():
    assert page_state(page("x", "<p>short</p>")) == "thin"
    result = detect("https://example.test", fetcher=lambda url: page(url, "captcha"))
    assert result["status"] == "unclear"


def test_follows_same_origin_bundle():
    html = LONG + '<script src="/app.js"></script>'
    def fetch(url):
        return page(url, 'const chat = "https://wa.me/' + ("9" * 12) + '"' if url.endswith("app.js") else html)
    result = detect("https://example.test", fetcher=fetch)
    assert result["status"] == "yes"
    assert "JS bundle" in result["evidence"][0]
