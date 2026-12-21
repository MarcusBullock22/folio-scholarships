"""Public RSS adapters. Never send an applicant's profile to a publisher."""

import html
import re
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from defusedxml.ElementTree import fromstring

SOURCES = {
    "Scholars4Dev": "https://www.scholars4dev.com/feed/",
    "UW Graduate Funding": "https://sites.uw.edu/gfis/feed/",
    "Scholarship Region": "https://www.scholarshipregion.com/feed/",
}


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


class FeedAdapter:
    """Validate one publisher's links before extracting listing metadata."""

    def accepts(self, title):
        return True

    def criteria(self, title, description):
        undergraduate = re.search(
            r"\bundergraduate scholarships?\b", title, re.IGNORECASE
        )
        mixed = re.search(r"\bgraduate\b|masters?|phd", title, re.IGNORECASE)
        return {
            "level": "Undergraduate" if undergraduate and not mixed else "",
            "school": "",
        }

    def parse(self, payload, source):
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
            if not self.accepts(title):
                continue
            words = sorted(set(re.findall("[a-z]{4,}", desc.lower())))
            yield {
                "title": title,
                "url": link,
                "tags": " ".join(words)[:1000],
                "date": deadline(desc),
                **self.criteria(title, desc),
            }


class GraduateFunding(FeedAdapter):
    def criteria(self, title, description):
        restricted = re.search(r"\bUW graduate students\b", description)
        return {
            "level": "Graduate",
            "school": "University of Washington" if restricted else "",
        }


class ScholarshipRegion(FeedAdapter):
    def accepts(self, title):
        return bool(re.search("scholar|fellowship|bursary|grant", title, re.IGNORECASE))


ADAPTERS = {
    "Scholars4Dev": FeedAdapter(),
    "UW Graduate Funding": GraduateFunding(),
    "Scholarship Region": ScholarshipRegion(),
}


def parse_feed(payload, source):
    return ADAPTERS[source].parse(payload, source)


def download(source):
    req = Request(SOURCES[source], headers={"User-Agent": "FolioScholarshipReader/1.1"})
    with urlopen(req, timeout=15) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("Oversized feed")
        return data
