# city-events

Scrapes US municipal government calendar pages for free community events and publishes the results as a flat JSON file served via GitHub Pages.

**Live endpoint:** `https://mission-mischief.github.io/city-events/data/events.json`

**Records:** <!-- RECORD_COUNT_START -->0<!-- RECORD_COUNT_END -->

---

## What it does

1. Checks sitemaps across ~13,700 US city websites for calendar URLs
2. Scrapes those calendar pages for structured event data (microdata + ld+json)
3. Filters out meetings, canceled events, and governance board entries
4. Joins city centroid coordinates so events can be filtered by player radius
5. Builds a `maps_url` for each event so players can navigate directly from the app
6. Publishes `data/events.json` — refreshed automatically on the 1st of every month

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
| `address` | string\|null | Street address extracted from location |
| `maps_url` | string\|null | Google Maps deep link |
| `event_url` | string\|null | Source event page |
| `hasEvents` | boolean | Always `false` — record IS the event |
| `lastUpdated` | null | Reserved |

---

## Refresh schedule

Runs on the 1st of every month at 3AM UTC via GitHub Actions. Can also be triggered manually via `workflow_dispatch`.

---

## Data sources

**Municipal website list**
Cai, M., Huang, H., & Decaminada, T. (2023). Local data at a national scale: Introducing a dataset of official municipal websites in the United States for text-based analytics. *Environment and Planning B: Urban Analytics and City Science*, 50(7), 1988–1993. https://doi.org/10.1177/23998083231190961

**ZIP code centroids**
SimpleMaps US ZIP Codes Database. https://simplemaps.com/data/us-zips

---

## License

MIT
