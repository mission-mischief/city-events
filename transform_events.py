"""
Transform city_events_clean.csv -> events.json
- Joins city centroid lat/lng from uszips.csv
- Builds maps_url from location string (address hyperlink for navigation)
- Drops rows with no name or no startDate
- Output: data/events.json
"""

import csv
import json
import re
import os
from collections import defaultdict
from urllib.parse import quote_plus

EVENTS_IN  = 'city_events_clean.csv'
ZIPS_IN    = 'uszips.csv'
OUTPUT     = 'data/events.json'

# ── build city centroid lookup from uszips ─────────────────────────────────────

def build_centroids(zips_path):
    coords = defaultdict(list)
    with open(zips_path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            key = (r['city'].strip().lower(), r['state_name'].strip().lower())
            coords[key].append((float(r['lat']), float(r['lng'])))
    return {
        key: (
            round(sum(c[0] for c in pts) / len(pts), 6),
            round(sum(c[1] for c in pts) / len(pts), 6),
        )
        for key, pts in coords.items()
    }

# ── extract address from location string ──────────────────────────────────────
# location field looks like: "Room 12 711 W. 2nd Wichita KS 67203"
# or just:                   "O.J. Watson Park 3022 S McLean Blvd Wichita KS 67217"
# Strategy: find the first number that looks like a street number and take from there

STREET_NUM = re.compile(r'\b\d+\s+\w')

def extract_address(location):
    if not location:
        return ''
    m = STREET_NUM.search(location)
    return location[m.start():].strip() if m else location.strip()

def maps_url(address):
    if not address:
        return ''
    return 'https://www.google.com/maps/search/?api=1&query=' + quote_plus(address)

# ── main ───────────────────────────────────────────────────────────────────────

def main():
    centroids = build_centroids(ZIPS_IN)

    events = []
    skipped_no_name = skipped_no_date = skipped_no_coords = 0

    with open(EVENTS_IN, newline='', encoding='utf-8') as f:
        for i, row in enumerate(csv.DictReader(f)):
            if not row['name'].strip():
                skipped_no_name += 1
                continue
            if not row['startDate'].strip():
                skipped_no_date += 1
                continue

            key = (row['MUNICIPALITY'].strip().lower(), row['STATE'].strip().lower())
            coords = centroids.get(key)
            if not coords:
                skipped_no_coords += 1
                continue

            lat, lng = coords
            addr     = extract_address(row['location'])

            events.append({
                'id':        f"evt_{row['GEOID']}_{i:05d}",
                'name':      row['name'].strip(),
                'type':      'event',
                'subtype':   'city_event',
                'city':      row['MUNICIPALITY'],
                'state':     row['STATE'],
                'lat':       lat,
                'lng':       lng,
                'startDate': row['startDate'].strip(),
                'endDate':   row['endDate'].strip() or None,
                'address':   addr or None,
                'maps_url':  maps_url(addr) if addr else None,
                'event_url': row['event_url'].strip() or None,
                'hasEvents': False,
                'lastUpdated': None,
            })

    os.makedirs('data', exist_ok=True)
    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(events, f, indent=2)

    print(f'Events written:      {len(events):,}  -> {OUTPUT}')
    print(f'Skipped no name:     {skipped_no_name}')
    print(f'Skipped no date:     {skipped_no_date}')
    print(f'Skipped no centroid: {skipped_no_coords}')

if __name__ == '__main__':
    main()
