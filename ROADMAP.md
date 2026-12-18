# missionmischief-city-events — Roadmap
*City calendar scraper pipeline. Feeds `missionmischief-events` repo with real free community events.*

---

## What This Repo Does

Scrapes US municipal government calendar pages for free community events.
Output feeds the `missionmischief-events` data repo, which the game consumes at:
`https://missionmischief-events.github.io/data/events.json`

No API keys. No paid services. Pure sitemap crawling + structured data extraction.

---

## Source Data

**`UScityURL.csv`** — 19,518 US municipal websites (Cai, Huang & Decaminada, 2023).
13,724 of those have a confirmed website. That's the universe we work from.

---

## Pipeline Phases

### Phase 1 — Check Sitemaps `phase1_check_sitemaps.py`
**Input:** `UScityURL.csv`
**Output:** `sitemap_status.csv`

Hits each city's `robots.txt` and common sitemap paths to find whether a sitemap exists and where it lives.
Resumable via checkpoint — reads `sitemap_status.csv` on startup and skips already-checked cities.

**Result:** ~13,724 cities checked. Sitemap found or not found per city.

---

### Phase 2 — Parse Sitemaps `phase2_parse_sitemaps.py`
**Input:** `sitemap_status.csv`
**Output:** `sitemap_urls_events.csv`, `sitemap_urls_legal.csv`

Fetches each sitemap and extracts URLs. Filters into two buckets:
- `/calendar` patterns → `sitemap_urls_events.csv`
- `/ordinance`, `/code`, `/municipal-code` patterns → `sitemap_urls_legal.csv`

Resumable. Multiple URLs per city/GEOID are expected — Phase 3 deduplicates.

**Result:** `sitemap_urls_events.csv` populated with calendar page candidates across thousands of cities.

---

### Phase 3 — Scrape Events `phase3_scrape_events.py` ✅ Done
**Input:** `sitemap_urls_events.csv`
**Output:** `city_events.csv`, `city_events_no_signal.csv`

Filters `sitemap_urls_events.csv` for `/calendar` URLs, one per GEOID.
Two extraction methods in order:
1. Microdata (`itemprop`) — walks up the DOM from `startDate` nodes
2. ld+json fallback — parses `<script type="application/ld+json">` blocks for `@type: Event`

Resume logic: reads both output CSVs on startup, skips any GEOID already present in either.
Writes incrementally with `flush()` after every city — safe to interrupt and resume.

**Final result:** 31,865 events across cities. 2,281 cities flagged with no signal.

**Output fields:** `GEOID, MUNICIPALITY, STATE, page_url, name, startDate, endDate, location, event_url, method`
**No-signal fields:** `GEOID, MUNICIPALITY, STATE, page_url, status`

**Why large cities (NYC, Houston, Phoenix) don't appear:**
Their sitemaps don't use a `/calendar` URL pattern. They weren't missed — they were legitimately excluded by the filter. Their event data would require a custom scraper per city, which is out of scope for this phase.

---

## Current State

| File | Records | Status |
|---|---|---|
| `UScityURL.csv` | 19,518 cities | Source — not modified |
| `sitemap_status.csv` | ~13,724 rows | Done |
| `sitemap_urls_events.csv` | Multiple URLs per city | Done |
| `city_events.csv` | 31,865 events | ✅ Done |
| `city_events_no_signal.csv` | 2,281 cities | ✅ Done |

---

## Next Steps

### Step 1 — Clean and normalize `city_events.csv`
- Deduplicate events (same name + startDate + GEOID)
- Normalize `startDate` / `endDate` to ISO 8601
- Filter out past events (anything before today at run time)
- Drop rows with no `name` or no `startDate`

### Step 2 — Transform to `events.json`
Convert cleaned CSV to the schema the game expects:

```json
{
  "id": "evt_1600000US0644000_001",
  "locationId": null,
  "locationName": "City of Riverside",
  "locationCity": "Riverside",
  "locationState": "CA",
  "locationLat": null,
  "locationLng": null,
  "title": "Free Summer Concert",
  "startDate": "2025-07-04",
  "endDate": "2025-07-04",
  "location": "Fairmount Park",
  "url": "https://www.riversideca.gov/calendar/event/123",
  "source": "city_calendar",
  "lastUpdated": "2025-07-01"
}
```

`locationLat` / `locationLng` are null for now — can be enriched later by joining against the libraries/museums repos on city+state.

### Step 3 — Publish to GitHub Pages
- Push `events.json` to `missionmischief-events` repo under `data/`
- Enable GitHub Pages on that repo
- Verify endpoint: `https://missionmischief-events.github.io/data/events.json`

### Step 4 — GitHub Actions: Monthly Refresh
Automate the full pipeline to rerun on the 1st of every month.

```yaml
# .github/workflows/scrape.yml
on:
  schedule:
    - cron: '0 3 1 * *'   # 3AM UTC, 1st of every month
  workflow_dispatch:        # manual trigger
```

**Job steps:**
1. Checkout repo
2. Set up Python + install `requests`, `beautifulsoup4`
3. Delete existing `city_events.csv` and `city_events_no_signal.csv` (full rerun, not resume)
4. Run `phase3_scrape_events.py`
5. Run clean + transform script → produce `events.json`
6. Commit `events.json` back to repo (or push to `missionmischief-events` via deploy key)
7. Trigger GitHub Pages rebuild

**Runtime estimate:** ~40–60 min for full scrape at 0.5s delay across ~3,700 calendar cities.
GitHub Actions 6-hour limit is not a concern.

**Note on resume vs. full rerun in CI:**
The resume logic exists for local development (WiFi drops, interruptions).
In GitHub Actions, always do a clean full rerun — delete both CSVs before running so the monthly output reflects current city calendar state, not a mix of old and new data.

---

## Repo Structure (target)

```
missionmischief-city-events/
├── UScityURL.csv                  # source — 19,518 US municipal websites
├── sitemap_status.csv             # phase 1 output
├── sitemap_urls_events.csv        # phase 2 output
├── sitemap_urls_legal.csv         # phase 2 output (legal pipeline, separate)
├── city_events.csv                # phase 3 output — raw scraped events
├── city_events_no_signal.csv      # phase 3 output — cities with no data
├── phase1_check_sitemaps.py
├── phase2_parse_sitemaps.py
├── phase3_scrape_events.py
├── clean_events.py                # step 1 — dedupe, normalize, filter past events
├── transform_events.py            # step 2 — CSV → events.json
├── .github/
│   └── workflows/
│       └── scrape.yml             # monthly GitHub Action
├── .gitignore
└── ROADMAP.md
```

---

## What This Feeds

The game fetches events at runtime:
```js
events: 'https://missionmischief-events.github.io/data/events.json'
```

Cached in localStorage with a 24-hour TTL.
Events are used to generate `goodwill` mission cards that send players to real free community events near them.
Libraries and museums have been trying to reach younger audiences for years. This is how they get them.
