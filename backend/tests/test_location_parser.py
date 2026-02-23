"""Tests for location normalization."""

import pytest
from app.enrichment.location_parser import normalize_location
from app.models.job import LocationNormalized


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Seattle, WA", LocationNormalized.SEATTLE),
        ("Redmond, Washington, USA", LocationNormalized.SEATTLE),
        ("Bellevue, WA", LocationNormalized.SEATTLE),
        ("Kirkland, WA, United States", LocationNormalized.SEATTLE),
        ("Vancouver, BC, Canada", LocationNormalized.VANCOUVER),
        ("Vancouver, British Columbia", LocationNormalized.VANCOUVER),
        ("Bengaluru, Karnataka, India", LocationNormalized.BENGALURU),
        ("Bangalore, India", LocationNormalized.BENGALURU),
        ("Hyderabad, Telangana, India", LocationNormalized.HYDERABAD),
        ("Chennai, Tamil Nadu, India", LocationNormalized.CHENNAI),
        ("Remote", LocationNormalized.REMOTE),
        ("Worldwide / Remote", LocationNormalized.REMOTE),
        ("Austin, TX", LocationNormalized.OTHER),
        ("New York, NY", LocationNormalized.OTHER),
        (None, LocationNormalized.OTHER),
        ("", LocationNormalized.OTHER),
    ],
)
def test_normalize_location(raw, expected):
    assert normalize_location(raw) == expected
