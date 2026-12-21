"""Stable comparison keys for award links."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def identity(url):
    parts = urlsplit(url)
    query = sorted(
        (k, v) for k, v in parse_qsl(parts.query) if not k.lower().startswith("utm_")
    )
    return urlunsplit(
        (
            "https",
            parts.netloc.lower().removeprefix("www."),
            parts.path.rstrip("/"),
            urlencode(query),
            "",
        )
    )
