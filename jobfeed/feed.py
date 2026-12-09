"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
_TRACKING_PARAMS = {"ref", "source", "trk", "fbclid", "gclid", "mc_cid", "mc_eid"}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    c = " ".join((city or "").split())
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", e)]
    if not nums:
        return None
    low = min(nums)
    return int(low) if low.is_integer() else low


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience", ""))
    return y is not None and y <= 1


def _canonical_url(url):
    if not url:
        return ""
    parts = urlsplit(url.strip())
    params = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING_PARAMS
    ]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), urlencode(sorted(params)), ""))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, or same URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        key = (
            " ".join((j.get("company") or "").split()).lower(),
            " ".join((j.get("title") or "").split()).lower(),
            normalize_city(j.get("city") or "").lower(),
        )
        url = _canonical_url(j.get("url"))
        if key in seen_keys or (url and url in seen_urls):
            continue
        seen_keys.add(key)
        if url:
            seen_urls.add(url)
        out.append(j)
    return out


def fresher_feed(jobs):
    return [
        dict(j, city=normalize_city(j.get("city", "")))
        for j in dedupe(j for j in jobs if is_fresher(j))
    ]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter cleaned jobs by city, role substring, and fresher eligibility, newest first."""
    base = fresher_feed(jobs) if fresher_only else [
        dict(j, city=normalize_city(j.get("city", ""))) for j in dedupe(jobs)
    ]
    target_city = normalize_city(city) if city and city.strip() else None
    needle = role_contains.strip().lower() if role_contains and role_contains.strip() else None
    results = [
        j for j in base
        if (not target_city or j["city"] == target_city)
        and (not needle or needle in (j.get("title") or "").lower())
    ]
    return sorted(results, key=lambda j: j.get("posted_on") or "", reverse=True)
