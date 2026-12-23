# city-events

Aggregator for the Mission Mischief city events pipeline. Merges scraped event data from 4 feeder repos, transforms it, and publishes a flat JSON file via GitHub Pages.

**Live endpoint:** `https://mission-mischief.github.io/city-events/data/events.json`

**Records:** <!-- RECORD_COUNT_START -->16337<!-- RECORD_COUNT_END -->

---

## Architecture

Scraping is split across 4 feeder repos by state to stay within GitHub Actions' 6-hour limit. Each feeder runs in parallel, scrapes its slice of ~13,700 US city websites, and commits `city_events_clean.csv`. This repo fetches all 4, merges them, and publishes `events.json`.

| Repo | States | Cities |
|---|---|---|
| `city-events-1` | TX, IL, PA, CT, DE, ME, RI, VT, NH, NV | ~2,672 |
| `city-events-2` | MN, WI, IA, OH, KS, IN, MI, MA | ~3,649 |
| `city-events-3` | NY, NC, MO, FL, GA, CA, NJ, WA, NE | ~3,591 |
| `city-events-4` | AL, AK, AZ, AR, CO, ID, KY, LA, MD, MS, MT, NM, ND, OK, OR, SC, SD, TN, UT, VA, WV, WY | ~3,810 |

---

## Schedule

- **Feeders** — run every other Monday at 3AM UTC
- **Aggregator** — runs every other Monday at 11AM UTC (after feeders finish)

---

## What the aggregator does

1. Fetches `city_events_clean.csv` from all 4 feeder repos via raw GitHub URLs
2. Merges into a single dataset
3. Joins city centroid lat/lng from `uszips.csv`
4. Extracts street address and builds a Google Maps deep link per event
5. Publishes `data/events.json`
6. Updates README record count

---

## Output schema

```json
{
  "id": "evt_1600000US2079000_00042",
  "name": "Free Summer Concert",
  "type": "event",
  "subtype": "city_event",
  "city": "Wichita",
  "state": "Kansas",
  "lat": 37.692625,
  "lng": -97.327371,
  "startDate": "2025-07-04T18:00:00",
  "endDate": null,
  "address": "3022 S McLean Blvd Wichita KS 67217",
  "maps_url": "https://www.google.com/maps/search/?api=1&query=3022+S+McLean+Blvd+Wichita+KS+67217",
  "event_url": "https://www.wichita.gov/calendar/event/123",
  "hasEvents": false,
  "lastUpdated": null
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | string | `evt_{GEOID}_{index}` |
| `name` | string | Event title |
| `type` | string | Always `"event"` |
| `subtype` | string | Always `"city_event"` |
| `city` | string | Municipality name |
| `state` | string | Full state name |
| `lat` | number | City centroid |
| `lng` | number | City centroid |
| `startDate` | string | ISO 8601 |
| `endDate` | string\|null | ISO 8601 or null |
| `address` | string\|null | Street address extracted from location field |
| `maps_url` | string\|null | Google Maps deep link |
| `event_url` | string\|null | Source event page |
| `hasEvents` | boolean | Always `false` — record IS the event |
| `lastUpdated` | null | Reserved |

---

## Data sources

**Municipal website list**
Cai, M., Huang, H., & Decaminada, T. (2023). Local data at a national scale: Introducing a dataset of official municipal websites in the United States for text-based analytics. *Environment and Planning B: Urban Analytics and City Science*, 50(7), 1988–1993. https://doi.org/10.1177/23998083231190961

**ZIP code centroids**
SimpleMaps US ZIP Codes Database. https://simplemaps.com/data/us-zips

---

## License

MIT
