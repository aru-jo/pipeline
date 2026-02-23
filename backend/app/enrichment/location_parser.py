"""Normalize raw location strings to a canonical LocationNormalized enum value."""

from __future__ import annotations

import re

from app.models.job import LocationNormalized

_RULES: list[tuple[re.Pattern[str], LocationNormalized]] = [
    # Remote
    (re.compile(r"\bremote\b|\bworldwide\b|\banywhere\b", re.I), LocationNormalized.REMOTE),
    # Seattle metro (Redmond, Bellevue, Kirkland, Bothell, Tacoma, etc.)
    (re.compile(r"\b(seattle|redmond|bellevue|kirkland|bothell|tacoma|renton|issaquah)\b", re.I), LocationNormalized.SEATTLE),
    (re.compile(r"\bwashington\b.*\b(usa?|united states)\b", re.I), LocationNormalized.SEATTLE),
    (re.compile(r",\s*wa\b", re.I), LocationNormalized.SEATTLE),
    # Vancouver, BC (not Vancouver, WA — that falls through to OTHER)
    (re.compile(r"\bvancouver\b.*\b(bc|british columbia|canada)\b", re.I), LocationNormalized.VANCOUVER),
    (re.compile(r"\bbritish columbia\b", re.I), LocationNormalized.VANCOUVER),
    # Bengaluru / Bangalore
    (re.compile(r"\b(bengaluru|bangalore)\b", re.I), LocationNormalized.BENGALURU),
    # Hyderabad
    (re.compile(r"\bhyderabad\b", re.I), LocationNormalized.HYDERABAD),
    # Chennai
    (re.compile(r"\b(chennai|madras)\b", re.I), LocationNormalized.CHENNAI),
]


def normalize_location(raw: str | None) -> LocationNormalized:
    """Return a canonical location bucket for a raw location string."""
    if not raw:
        return LocationNormalized.OTHER
    for pattern, result in _RULES:
        if pattern.search(raw):
            return result
    return LocationNormalized.OTHER
