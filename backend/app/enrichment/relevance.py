"""LLM-based job relevance scoring using Claude Haiku.

Scores job postings 0-100 for fit against a senior backend/platform/infra
engineering profile (AWS L5 targeting L5-L6 equivalent roles).

Requires: pip install anthropic
Set ANTHROPIC_API_KEY in environment. If not set, all scoring silently returns
None (graceful degradation — ingest continues without scores).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# In-process cache: (title.lower(), company.lower()) -> score (int)
# Avoids re-scoring identical title+company pairs within one process run.
_score_cache: dict[tuple[str, str], int] = {}

_SYSTEM_PROMPT = """\
You are evaluating job postings for a software engineer currently at AWS L5 \
(SDE II — not "Senior"; Senior at AWS is L6). They are targeting:
- Level: L5-equivalent (SDE II, Software Engineer II, Engineer II) OR \
L6-equivalent (Senior SWE, Senior Engineer, SDE III). \
NOT junior/entry. NOT Staff Engineer, Senior Staff, Principal Engineer, \
Distinguished Engineer, Fellow, Engineering Manager, or any higher IC/management \
level — those are too senior and should score below 25. \
Titles containing "Principal", "Staff", "Director", "VP", "Head of", \
or "Manager" should score below 25.
- Domain: backend engineering, platform engineering, infrastructure, \
distributed systems, developer tooling, AI/ML infrastructure \
(NOT ML research/modeling).
- Explicitly excluded: iOS, Android, embedded, firmware, ML Engineer \
(research/modeling), data scientist, pure frontend, QA/SDET.

Score each job 0-100 for fit. 80+ = strong match, 50-79 = possible, \
below 50 = poor fit.

Return ONLY a JSON array, one object per job:
[{"id": <id>, "score": <0-100>}]

Do not include any text outside the JSON array.\
"""


def _build_user_message(jobs: list[tuple[int, str, str]]) -> str:
    lines = ["Score these jobs:"]
    for i, (job_id, title, company) in enumerate(jobs, start=1):
        lines.append(f'{i}. [id={job_id}] "{title}" at {company}')
    return "\n".join(lines)


def _strip_fences(content: str) -> str:
    """Strip markdown code fences if the model wraps its response."""
    s = content.strip()
    if s.startswith("```"):
        # Drop the opening fence line and trailing fence
        lines = s.splitlines()
        # First line is ```json or ```, last line is ```
        inner = lines[1:] if lines[-1].strip() == "```" else lines[1:]
        if inner and inner[-1].strip() == "```":
            inner = inner[:-1]
        s = "\n".join(inner).strip()
    return s


def _parse_response(content: str, jobs: list[tuple[int, str, str]]) -> dict[int, int]:
    """Parse the JSON array returned by the LLM into {job_id: score}."""
    try:
        data: list[dict[str, Any]] = json.loads(_strip_fences(content))
    except json.JSONDecodeError as exc:
        logger.warning("Relevance scoring: JSON parse error", error=str(exc), raw=content[:200])
        return {}

    scores: dict[int, int] = {}
    for item in data:
        try:
            job_id = int(item["id"])
            score = int(item["score"])
            score = max(0, min(100, score))  # clamp to [0, 100]
            scores[job_id] = score
        except (KeyError, ValueError, TypeError) as exc:
            logger.warning("Relevance scoring: malformed item", item=item, error=str(exc))
    return scores


async def score_jobs(jobs: list[tuple[int, str, str]]) -> dict[int, int]:
    """Score jobs by relevance using Claude Haiku.

    Args:
        jobs: list of (job_id, title, company_name) tuples.

    Returns:
        dict mapping job_id -> relevance_score (0-100).
        Jobs that fail or are skipped are omitted from the result.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        logger.debug("ANTHROPIC_API_KEY not set — skipping relevance scoring")
        return {}

    if not jobs:
        return {}

    # Separate cached from uncached
    cached_scores: dict[int, int] = {}
    uncached: list[tuple[int, str, str]] = []

    for job_id, title, company in jobs:
        cache_key = (title.lower(), company.lower())
        if cache_key in _score_cache:
            cached_scores[job_id] = _score_cache[cache_key]
        else:
            uncached.append((job_id, title, company))

    if not uncached:
        return cached_scores

    # Call the API in batches of up to 50
    batch_size = 50
    all_scores: dict[int, int] = dict(cached_scores)

    try:
        from anthropic import AsyncAnthropic
    except ImportError:
        logger.warning(
            "anthropic package not installed — skipping relevance scoring. "
            "Run: pip install anthropic"
        )
        return {}

    client = AsyncAnthropic(api_key=api_key)

    for batch_start in range(0, len(uncached), batch_size):
        batch = uncached[batch_start : batch_start + batch_size]
        user_message = _build_user_message(batch)

        for attempt in range(3):
            try:
                response = await client.messages.create(
                    model="claude-haiku-4-5",
                    max_tokens=2048,
                    system=_SYSTEM_PROMPT,
                    messages=[
                        {"role": "user", "content": user_message},
                        {"role": "assistant", "content": "["},
                    ],
                )
                # Prepend the prefill character we forced
                content = "[" + response.content[0].text
                batch_scores = _parse_response(content, batch)

                # Populate cache and merge results
                for job_id, title, company in batch:
                    if job_id in batch_scores:
                        cache_key = (title.lower(), company.lower())
                        _score_cache[cache_key] = batch_scores[job_id]
                all_scores.update(batch_scores)

                # Brief pause to stay under 10k output tokens/minute rate limit
                await asyncio.sleep(0.5)
                break  # success

            except Exception as exc:
                err = str(exc)
                is_rate_limit = "429" in err or "rate_limit" in err
                if is_rate_limit and attempt < 2:
                    wait = 30 * (attempt + 1)
                    logger.warning("Rate limited — retrying after %ds", wait, attempt=attempt + 1)
                    await asyncio.sleep(wait)
                else:
                    logger.warning(
                        "Relevance scoring API call failed",
                        error=err,
                        batch_size=len(batch),
                    )
                    break  # give up on this batch, continue to next

    return all_scores
