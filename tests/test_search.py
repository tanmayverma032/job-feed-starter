from pathlib import Path

import pytest

from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, normalize_city, search

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def test_normalize_city_aliases_and_whitespace():
    assert normalize_city("  Gurgaon ") == "Gurugram"
    assert normalize_city("DELHI") == "New Delhi"
    assert normalize_city("Navi  Mumbai") == "Mumbai"
    assert normalize_city("Remote") == "Remote"
    assert normalize_city("") == ""


def test_min_years_and_is_fresher_edge_cases():
    assert min_years("0 to 1 year") == 0
    assert min_years("Freshers welcome") == 0
    assert min_years("Internship") == 0
    assert min_years("1.5-3 years") == 1.5
    assert min_years("") is None
    assert is_fresher({"experience": "0-2 yrs"}) is True
    assert is_fresher({"experience": "1-3 years"}) is True
    assert is_fresher({"experience": "1.5-3 years"}) is False
    assert is_fresher({"experience": "2+ years"}) is False
    assert is_fresher({}) is False


def test_dedupe_handles_aliases_urls_and_missing_url():
    jobs = [
        {"company": "Acme", "title": "Analyst", "city": "Bangalore", "url": "https://x/1"},
        {"company": "Acme", "title": "Analyst", "city": "Bengaluru", "url": "https://x/2"},
        {"company": "Acme", "title": "Analyst - Junior", "city": "Pune", "url": "https://x/1?utm_source=feed&ref=mail"},
        {"company": "Beta", "title": "Dev", "city": "Pune", "url": "https://x/job?id=1"},
        {"company": "Gamma", "title": "PM", "city": "Pune", "url": "https://x/job?id=2"},
        {"company": "Delta", "title": "QA", "city": "Pune"},
        {"company": "delta", "title": "qa", "city": "PUNE"},
    ]
    out = dedupe(jobs)
    assert [j["company"] for j in out] == ["Acme", "Beta", "Gamma", "Delta"]


def test_fresher_feed_not_shadowed_by_senior_post():
    jobs = [
        {"company": "Acme", "title": "Backend Engineer", "city": "Delhi", "experience": "5+ years", "url": "https://x/1"},
        {"company": "Acme", "title": "Backend Engineer", "city": "New Delhi", "experience": "0-1 years", "url": "https://x/2"},
    ]
    out = fresher_feed(jobs)
    assert len(out) == 1
    assert out[0]["city"] == "New Delhi"
    assert out[0]["experience"] == "0-1 years"


def test_search_filters_and_sorts_newest_first():
    jobs = load(DATA_PATH)
    pune_analysts = search(jobs, city="PUNE", role_contains="analyst")
    assert pune_analysts
    assert all(j["city"] == "Pune" for j in pune_analysts)
    assert all("analyst" in j["title"].lower() for j in pune_analysts)
    assert all(is_fresher(j) for j in pune_analysts)

    bengaluru_fresher = search(jobs, city="bangalore")
    bengaluru_all = search(jobs, city="Bengaluru", fresher_only=False)
    assert len(bengaluru_all) > len(bengaluru_fresher) > 0
    assert all(j["city"] == "Bengaluru" for j in bengaluru_all)
    dates = [j["posted_on"] for j in bengaluru_all]
    assert dates == sorted(dates, reverse=True)

    assert len(search(jobs, city="  ", role_contains="  ")) == len(fresher_feed(jobs))


def test_jobs_http_endpoint():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from app import app

    client = TestClient(app)

    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["status"] == "ok"

    res = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list) and len(data) >= 1
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in data)
    assert [j["posted_on"] for j in data] == sorted((j["posted_on"] for j in data), reverse=True)

    all_pune = client.get("/jobs", params={"city": "pune", "fresher_only": "false"}).json()
    fresher_pune = client.get("/jobs", params={"city": "pune"}).json()
    assert len(all_pune) > len(fresher_pune) > 0

    bad = client.get("/jobs", params={"fresher_only": "notabool"})
    assert bad.status_code == 422
