import requests
from lxml import html as lh

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) KBHub/1.0"}


def search(query: str, limit: int = 3) -> list[dict]:
    try:
        r = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers=UA,
            timeout=15,
        )
        r.raise_for_status()
        doc = lh.fromstring(r.text)
        out = []
        for a in doc.cssselect("a.result__a")[:limit]:
            url = a.get("href", "")
            if "uddg=" in url:
                from urllib.parse import parse_qs, urlparse

                url = parse_qs(urlparse(url).query).get("uddg", [url])[0]
            out.append({"title": a.text_content().strip(), "url": url})
        return out
    except Exception:
        return []


def fetch_text(url: str, max_chars: int = 3000) -> str:
    try:
        r = requests.get(url, headers=UA, timeout=15)
        r.raise_for_status()
        doc = lh.fromstring(r.content)
        for bad in doc.xpath("//script|//style|//nav|//header|//footer|//noscript"):
            bad.getparent().remove(bad)
        text = " ".join(doc.text_content().split())
        return text[:max_chars]
    except Exception:
        return ""
