"""Tests for scraper parsing logic (mocked HTTP)."""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.scrapers.greenhouse import GreenhouseScraper
from app.scrapers.lever import LeverScraper


class TestGreenhouseScraper:
    def test_parse_basic_job(self):
        scraper = GreenhouseScraper()
        raw_job_data = {
            "id": 123456,
            "title": "Senior Software Engineer",
            "absolute_url": "https://boards.greenhouse.io/stripe/jobs/123456",
            "location": {"name": "Seattle, WA"},
            "content": "<p>Job description here</p>",
        }
        raw = scraper._parse(raw_job_data, "Stripe")

        assert raw.external_id == "123456"
        assert raw.title == "Senior Software Engineer"
        assert raw.company_name == "Stripe"
        assert raw.location_raw == "Seattle, WA"
        assert raw.remote_ok is False
        assert raw.description_html == "<p>Job description here</p>"

    def test_parse_remote_job(self):
        scraper = GreenhouseScraper()
        raw_job_data = {
            "id": 789,
            "title": "Backend Engineer",
            "absolute_url": "https://boards.greenhouse.io/company/jobs/789",
            "location": {"name": "Remote - United States"},
            "content": None,
        }
        raw = scraper._parse(raw_job_data, "Acme")
        assert raw.remote_ok is True

    def test_parse_missing_location(self):
        scraper = GreenhouseScraper()
        raw_job_data = {
            "id": 1,
            "title": "Engineer",
            "absolute_url": "https://example.com",
        }
        raw = scraper._parse(raw_job_data, "Corp")
        assert raw.location_raw is None


class TestLeverScraper:
    def test_parse_basic_job(self):
        scraper = LeverScraper()
        raw_job_data = {
            "id": "abc-123",
            "text": "Software Engineer II",
            "hostedUrl": "https://jobs.lever.co/notion/abc-123",
            "applyUrl": "https://jobs.lever.co/notion/abc-123/apply",
            "categories": {
                "location": "New York, NY",
                "commitment": "Full-time",
            },
            "description": "<p>Description</p>",
        }
        raw = scraper._parse(raw_job_data, "Notion")

        assert raw.external_id == "abc-123"
        assert raw.title == "Software Engineer II"
        assert raw.company_name == "Notion"
        assert raw.location_raw == "New York, NY"
        assert raw.apply_url == "https://jobs.lever.co/notion/abc-123/apply"

    def test_parse_remote_commitment(self):
        scraper = LeverScraper()
        raw_job_data = {
            "id": "xyz",
            "text": "Engineer",
            "hostedUrl": "https://jobs.lever.co/co/xyz",
            "categories": {
                "location": "Anywhere",
                "commitment": "Remote",
            },
        }
        raw = scraper._parse(raw_job_data, "RemoteCo")
        assert raw.remote_ok is True
