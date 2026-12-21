"""Public RSS adapters. Never send an applicant's profile to a publisher."""

import html
import logging
import re
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from defusedxml.ElementTree import fromstring

SOURCES = {
    "Scholars4Dev": "https://www.scholars4dev.com/feed/",
    "UW Graduate Funding": "https://sites.uw.edu/gfis/feed/",
    "Scholarship Region": "https://www.scholarshipregion.com/feed/",
}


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


def deadline(text):
    # A publication date, a past cycle or a partial date is not a deadline.
    match = re.search(
        r"\bdeadline\s*[:–-]\s*(?:[a-z]+day,?\s+)?([a-z]{3,9} \d{1,2},? 20\d\d|\d{1,2} [a-z]{3,9} 20\d\d)",
        text,
        re.IGNORECASE,
    )
    if match:
        for fmt in ("%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y"):
            try:
                return (
                    datetime.strptime(match[1].replace(",", ""), fmt).date().isoformat()
                )
            except ValueError:
                continue
    return ""


def parse_feed(payload, source):
    host = urlsplit(SOURCES[source]).hostname.removeprefix("www.")
    for item in fromstring(payload).findall("./channel/item"):
        title = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        parsed = urlsplit(link)
        if (
            parsed.scheme != "https"
            or (parsed.hostname or "").removeprefix("www.") != host
        ):
            raise ValueError("Unexpected feed link")
        desc = " ".join(
            html.unescape(
                re.sub("<[^>]*>", " ", item.findtext("description", ""))
            ).split()
        )
        if source == "Scholarship Region" and not re.search(
            "scholar|fellowship|bursary|grant", title, re.IGNORECASE
        ):
            continue
        words = sorted(set(re.findall("[a-z]{4,}", desc.lower())))
        yield {
            "title": title,
            "url": link,
            "tags": " ".join(words)[:1000],
            "date": deadline(desc),
            "school": "University of Washington"
            if re.search(r"\bUW graduate students\b", desc)
            else "",
            "level": "Graduate"
            if source == "UW Graduate Funding"
            else "Undergraduate"
            if re.search(r"\bundergraduate scholarships?\b", title, re.IGNORECASE)
            and not re.search(r"\bgraduate\b|masters?|phd", title, re.IGNORECASE)
            else "",
        }


def download(source):
    req = Request(SOURCES[source], headers={"User-Agent": "FolioScholarshipReader/1.1"})
    with urlopen(req, timeout=15) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("Oversized feed")
        return data


def refresh_all():
    from ingest import refresh

    report = {}
    for source in SOURCES:
        try:
            count = refresh(source=source)
            report[source] = "Cached" if count is None else f"{count} imported"
        except Exception as error:  # noqa: BLE001 - isolate failures between independent feeds
            logging.getLogger(__name__).warning(
                "%s refresh failed (%s)", source, type(error).__name__
            )
            report[source] = "Unavailable · previous listings retained"
    return report
