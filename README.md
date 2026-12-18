# city-events

Scrapes US municipal government calendar pages for free community events and publishes the results as a flat JSON file served via GitHub Pages.

**Live endpoint:** `https://mission-mischief.github.io/city-events/data/events.json`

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
  "city": "Wichita",
  "state": "Kansas",
  "lat": 37.692625,
  "lng": -97.327371,
  "name": "Free Summer Concert",
  "startDate": "2025-07-04T18:00:00",
  "endDate": null,
  "location": "O.J. Watson Park 3022 S McLean Blvd Wichita KS 67217",
  "address": "3022 S McLean Blvd Wichita KS 67217",
  "maps_url": "https://www.google.com/maps/search/?api=1&query=3022+S+McLean+Blvd+Wichita+KS+67217",
  "event_url": "https://www.wichita.gov/calendar/event/123",
  "source": "city_calendar"
}
```

---

## Data sources

**Municipal website list**
Cai, M., Huang, H., & Decaminada, T. (2023). Local data at a national scale: Introducing a dataset of official municipal websites in the United States for text-based analytics. *Environment and Planning B: Urban Analytics and City Science*, 50(7), 1988–1993. https://doi.org/10.1177/23998083231190961

**ZIP code centroids**
SimpleMaps US ZIP Codes Database. https://simplemaps.com/data/us-zips

---

## License

MIT
