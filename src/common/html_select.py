"""HTML selector extraction sole authority (patrol takeover111).

Direct use of parsel (BSD-3-Clause, Copyright Scrapy developers):
CSS or XPath extraction from pasted HTML only. Never fetches a URL.
Fail-closed: non-string/empty input or invalid selector -> None;
valid selector with no match -> [] honestly.
"""

_MAX_MATCHES = 200
_MAX_CHARS = 500


def html_select(html, selector):
    if type(html) is not str or not html.strip():
        return None
    if type(selector) is not str or not selector.strip():
        return None
    selector = selector.strip()
    from parsel import Selector
    try:
        root = Selector(text=html)
        if selector.startswith("/") or selector.startswith("("):
            found = root.xpath(selector).getall()
        else:
            found = root.css(selector).getall()
    except Exception:
        return None
    out = []
    for item in found[:_MAX_MATCHES]:
        if type(item) is not str:
            item = str(item)
        out.append(item[:_MAX_CHARS])
    return out
