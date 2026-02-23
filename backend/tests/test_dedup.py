"""Tests for the dedup engine."""

import pytest
from app.dedup.engine import compute_fingerprint


def test_fingerprint_is_deterministic():
    fp1 = compute_fingerprint("Senior Software Engineer", "Stripe", "Seattle, WA")
    fp2 = compute_fingerprint("Senior Software Engineer", "Stripe", "Seattle, WA")
    assert fp1 == fp2


def test_fingerprint_case_insensitive():
    fp1 = compute_fingerprint("senior software engineer", "stripe", "seattle, wa")
    fp2 = compute_fingerprint("SENIOR SOFTWARE ENGINEER", "STRIPE", "SEATTLE, WA")
    assert fp1 == fp2


def test_fingerprint_normalizes_whitespace():
    fp1 = compute_fingerprint("Senior  Software   Engineer", "Stripe", "Seattle,  WA")
    fp2 = compute_fingerprint("Senior Software Engineer", "Stripe", "Seattle, WA")
    assert fp1 == fp2


def test_different_jobs_different_fingerprints():
    fp1 = compute_fingerprint("Senior Software Engineer", "Stripe", "Seattle, WA")
    fp2 = compute_fingerprint("Staff Software Engineer", "Stripe", "Seattle, WA")
    assert fp1 != fp2


def test_fingerprint_length():
    fp = compute_fingerprint("Engineer", "Acme", "Remote")
    assert len(fp) == 64  # SHA-256 hex digest


def test_none_location():
    fp1 = compute_fingerprint("Engineer", "Acme", None)
    fp2 = compute_fingerprint("Engineer", "Acme", "")
    assert fp1 == fp2
