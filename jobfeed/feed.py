
"""Job feed cleaning, filtering and search utilities."""

import json
import re
from datetime import datetime, timezone

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    
}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def normalize_city(city):
    if not isinstance(city, str):
        return ""

    city = city.strip().lower()
    return CITY_ALIASES.get(city, city.title())


def min_years(experience):
    """Return the minimum accepted experience in years."""

    if not experience:
        return None

    experience = str(experience).lower()

    if "fresher" in experience or "intern" in experience:
        return 0

    numbers = re.findall(r"\d+", experience)
    return int(numbers[0]) if numbers else None


def is_fresher(job):
    """A job is suitable for freshers if it accepts 0 or 1 years."""

    years = min_years(job.get("experience", ""))
    return years is not None and years <= 1


def dedupe(jobs):
    """Remove duplicates using company, title and city."""

    seen = set()
    result = []

    for job in jobs:
        key = (
            str(job.get("company", "")).strip().lower(),
            str(job.get("title", "")).strip().lower(),
            normalize_city(job.get("city", "")).lower(),
        )

        if key not in seen:
            seen.add(key)
            result.append(job)

    return result


def fresher_feed(jobs):
    return [
        dict(job, city=normalize_city(job.get("city", "")))
        for job in dedupe(jobs)
        if is_fresher(job)
    ]


def _date_sort_key(job):
    """Find a supported posting date and convert it to a sortable timestamp."""

    date_fields = (
        "posted_on",
        "posted_at",
        "posted_date",
        "date_posted",
        "created_at",
        "created_date",
        "published_at",
        "date",
    )

    for field in date_fields:
        value = job.get(field)

        if not value:
            continue

        try:
            if isinstance(value, (int, float)):
                return float(value)

            parsed = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)

            return parsed.timestamp()

        except (ValueError, TypeError, OverflowError):
            continue

    # Jobs without a valid date are placed after dated jobs.
    return float("-inf")


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """
    Filter jobs by city, role and experience.
    Return matching jobs newest first.
    """

    results = []

    for job in jobs:
        if city and normalize_city(job.get("city", "")) != normalize_city(city):
            continue

        if role_contains:
            title = str(job.get("title", "")).lower()
            if str(role_contains).strip().lower() not in title:
                continue

        if fresher_only and not is_fresher(job):
            continue

        results.append(job)

    return sorted(results, key=_date_sort_key, reverse=True)
