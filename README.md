# Pipeline

A self-hosted job search aggregator with a dark, modern dashboard. Pulls listings from Greenhouse, Lever, Workday, Ashby, LinkedIn, and more — deduplicates them, scores them with an LLM, and lets you track applications through a Kanban board.

**No auto-apply. You stay in control.**

![Pipeline Dashboard](https://placehold.co/1200x600/09090f/6366f1?text=Pipeline+Dashboard)

---

## Features

- **Multi-source aggregation** — Greenhouse, Lever, Workday, Ashby, LinkedIn (and more via plugins)
- **Smart dedup** — same role from multiple sources = one card (SHA-256 fingerprint)
- **LLM relevance scoring** — Claude Haiku scores each job 0–100 for fit against your profile
- **Free-text location search** — filter by any city, country, or "Remote India"
- **Application tracker** — Kanban board: Saved → Applied → Interviewing → Offer
- **Real-time notifications** — SSE push when new matching jobs appear
- **Plugin architecture** — add a new source by dropping one file in `scrapers/`

---

## Fair Use & Ethics

**Please read this before deploying.**

Pipeline is designed for **personal, low-volume use** — one person's job search, running on their own machine. It is not designed to power bulk scraping, data resale, or automation at scale.

### Rate limits and crawl courtesy

- All scrapers include **random delays** between requests
- Playwright-based scrapers (Workday, LinkedIn) wait for full page load — no hammer-fire requests
- LinkedIn is **disabled by default** and has a minimum 240-minute interval when enabled. Do not lower it
- Tier 3 sources (LinkedIn, Naukri) use guest/public APIs — do not abuse them

### Robots.txt

- Scrapers only hit **public, documented job board APIs** (Greenhouse JSON API, Lever jobs API, Ashby API, Workday career portals)
- No scraper bypasses authentication, CAPTCHAs, or login walls
- If a site's `robots.txt` disallows automated access to their careers page, **do not enable that scraper**
- Check `robots.txt` before adding a new source

### What this tool is and is not

| ✅ Intended use | ❌ Not intended for |
|---|---|
| Personal job search aggregation | Bulk data collection or resale |
| Tracking your own applications | Running on behalf of multiple users |
| Self-hosted on your own machine | Hosted service without source site consent |
| Reading publicly listed job postings | Bypassing paywalls or login walls |

### Compliance

By using Pipeline, you agree to comply with the Terms of Service of each job board you scrape. The authors are not responsible for misuse of this software.

---

## Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python 3.11+) |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 async + Alembic |
| Scheduler | APScheduler |
| Browser automation | Playwright (Workday / LinkedIn only) |
| Frontend | Next.js 14 + shadcn/ui + Tailwind CSS |
| Realtime | Server-Sent Events + Redis |
| LLM scoring | Anthropic Claude Haiku (optional) |

---

## Quick Start

### Prerequisites
- Docker Desktop (or Docker Engine + Compose V2)
- `make`

### 1. Clone and configure

```bash
git clone https://github.com/yourusername/pipeline.git
cd pipeline

# Copies .env.example → .env and profile.example.yaml → config/profile.yaml
make setup
```

### 2. Add your Anthropic API key (optional — for LLM scoring)

Get a key at [console.anthropic.com](https://console.anthropic.com). Add it to `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Without this, jobs still appear — they just won't have a relevance score.

### 3. Edit your profile

```bash
$EDITOR config/profile.yaml
```

Key sections:
- `keywords` — job titles to flag as relevant (e.g. "Senior Software Engineer", "SDE II")
- `excluded_keywords` — titles to always exclude (e.g. "iOS", "Android", "Data Scientist")
- `locations` — cities for the `matches_location` flag
- `companies` — list of companies with their ATS tokens

### 4. Start everything

```bash
make dev
# Frontend: http://localhost:3000
# API docs:  http://localhost:8000/docs
```

### 5. Run your first scrape

```bash
# Scrape all configured Greenhouse companies
docker compose run --rm backend python -m app.cli scrape greenhouse

# Or scrape everything
docker compose run --rm backend python -m app.cli scrape all
```

Jobs appear in the dashboard within seconds.

### 6. Score existing jobs with LLM (optional)

```bash
docker compose run --rm backend python -u -m app.cli score
```

---

## Project Structure

```
pipeline/
├── config/
│   ├── profile.example.yaml   # Copy this to profile.yaml and customize
│   └── profile.yaml           # Your personal config — gitignored
├── backend/
│   └── app/
│       ├── scrapers/          # One file per job source
│       │   ├── base.py        # RawJob + BaseScraper (stable plugin contract)
│       │   ├── greenhouse.py
│       │   ├── lever.py
│       │   ├── workday.py
│       │   └── ...
│       ├── enrichment/        # Location parsing, LLM relevance scoring
│       ├── dedup/             # SHA-256 fingerprint deduplication
│       ├── api/v1/            # FastAPI REST endpoints
│       ├── models/            # SQLAlchemy ORM models
│       ├── scheduler/         # APScheduler job runners
│       └── notifications/     # SSE publisher (Redis pub/sub)
└── frontend/src/app/
    ├── dashboard/             # Job board with filters
    ├── tracker/               # Kanban application tracker
    ├── companies/             # Company directory
    └── settings/              # Source health + scrape controls
```

---

## Source Coverage

| Tier | Source | Method | Status | Default interval |
|------|--------|--------|--------|-----------------|
| 1 | Greenhouse | httpx (public JSON API) | ✅ Working | 30 min |
| 1 | Lever | httpx (public JSON API) | ✅ Working | 30 min |
| 1 | Ashby | httpx (public JSON API) | ✅ Working | 30 min |
| 2 | Workday | Playwright (response interception) | ✅ Working | 120 min |
| 2 | Google Careers | Playwright needed | ⚠️ Broken — endpoint changed | Disabled |
| 2 | Microsoft Careers | Playwright needed | ⚠️ Broken — endpoint changed | Disabled |
| 2 | Meta Careers | Playwright needed | ⚠️ Broken — CSRF | Disabled |
| 2 | Apple Jobs | Playwright needed | ⚠️ Broken — endpoint changed | Disabled |
| 3 | LinkedIn | httpx (guest API) | ✅ Working | 240 min, **disabled by default** |
| 3 | Naukri | Playwright | ⚠️ Needs selector update | Disabled |

> **Tier 3 note:** LinkedIn and Naukri use undocumented guest APIs. Always run them at the minimum interval and respect their Terms of Service. Pull requests that lower the minimum LinkedIn interval will not be accepted.

---

## Adding a New Job Source

1. Create `backend/app/scrapers/mysource.py`
2. Subclass `BaseScraper`, decorate with `@register`
3. Implement `async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]`
4. Add the source to `config/profile.yaml`

The registry auto-discovers it, the scheduler picks it up, and the Settings page shows its health.

```python
from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

@register
class MySourceScraper(BaseScraper):
    SOURCE_NAME = "mysource"
    SOURCE_TYPE = "custom"
    SCRAPE_INTERVAL_MINUTES = 60

    async def fetch_jobs(self):
        resp = await self.http.get("https://api.mysource.com/jobs")
        for job in resp.json()["jobs"]:
            yield RawJob(
                external_id=str(job["id"]),
                title=job["title"],
                company_name=job["company"],
                url=job["url"],
                apply_url=job.get("apply_url"),
                location_raw=job.get("location"),
                remote_ok=job.get("remote", False),
            )
```

**Before adding a new source, verify:**
- The endpoint is publicly accessible (no login required)
- The site's `robots.txt` allows automated access
- You're not bypassing any rate limiting or anti-bot measures

---

## Configuration Reference

```yaml
profile:
  keywords:
    - "Senior Software Engineer"
    - "SDE II"
    - "Backend Engineer"

  excluded_keywords:
    - "iOS"
    - "Android"
    - "Data Scientist"
    - "ML Engineer"

  locations:
    - "Seattle"
    - "Remote"
    - "Bengaluru"

  excluded_companies: []

  sources:
    greenhouse:
      enabled: true
      interval_minutes: 30
    linkedin:
      enabled: false        # Opt-in only — read the fair use section
      interval_minutes: 240 # Do not lower this

  companies:
    - name: "Stripe"
      domain: "stripe.com"
      greenhouse_token: "stripe"

    - name: "Notion"
      domain: "notion.so"
      ashby_token: "notion"

    - name: "Salesforce"
      domain: "salesforce.com"
      workday_subdomain: "salesforce"
      workday_domain: "wd12"
      workday_site: "External_Career_Site"
```

---

## LLM Relevance Scoring

When `ANTHROPIC_API_KEY` is set, Pipeline scores each new job 0–100 on ingest using Claude Haiku. The system prompt is in `backend/app/enrichment/relevance.py` — edit it to match your seniority level, domain, and exclusions.

**Cost estimate:** ~$0.25 per million output tokens. A typical backfill of 10,000 jobs costs ~$0.10–0.15. Ongoing cost is near-zero (only new jobs are scored).

To backfill existing jobs:
```bash
docker compose run --rm backend python -u -m app.cli score
```

To re-score everything (e.g. after editing the prompt):
```bash
docker compose run --rm backend python -u -m app.cli score --force
```

---

## Development

```bash
make test            # Run tests
make lint            # Ruff + mypy
make format          # Ruff format
make migrate         # Apply pending Alembic migrations

# Re-evaluate keyword matches after editing profile.yaml
docker compose run --rm backend python -m app.cli reindex
```

---

## Privacy

- **No external data collection** — everything stays on your machine
- **No credentials stored** — all scrapers use public, unauthenticated endpoints
- **No auto-apply** — you click Apply manually
- `config/profile.yaml` is gitignored and never committed

---

## License

MIT — see [LICENSE](LICENSE).

Use responsibly. Be a good citizen of the web.
