"""
Phase 3 — Scrape city calendar pages for free community events
Extracts: name, startDate, endDate, location, url
Methods: microdata (itemprop) → ld+json fallback
Flags cities that yield nothing from either method.
"""

import csv
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin

INPUT        = 'sitemap_urls_events.csv'
OUTPUT       = 'city_events.csv'
NO_SIGNAL    = 'city_events_no_signal.csv'
TIMEOUT      = 12
DELAY        = 0.5

HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; MissionMischief-Crawler/1.0; +https://missionmischief.online)'}

OUTPUT_FIELDS   = ['GEOID', 'MUNICIPALITY', 'STATE', 'page_url', 'name', 'startDate', 'endDate', 'location', 'event_url', 'method']
NO_SIG_FIELDS   = ['GEOID', 'MUNICIPALITY', 'STATE', 'page_url', 'status']

# ── extractors ────────────────────────────────────────────────────────────────

def extract_microdata(soup, page_url):
    events = []
    starts = soup.find_all(itemprop='startDate')
    for start in starts:
        node = start
        name = loc = end_el = link = None
        for _ in range(8):
            node = node.parent
            if node is None:
                break
            if not name:
                name = node.find(itemprop='name')
            if not loc:
                loc = node.find(itemprop='location') or node.find(itemprop='address')
            if not end_el:
                end_el = node.find(itemprop='endDate')
            if not link:
                link = node.find('a', href=True)
            if name:
                break
        if not name:
            continue
        loc_text = loc.get_text(separator=' ', strip=True) if loc else ''
        href = link['href'] if link else ''
        if href and not href.startswith('http'):
            href = urljoin(page_url, href)
        events.append({
            'name':      name.get_text(strip=True),
            'startDate': start.get('datetime') or start.get_text(strip=True),
            'endDate':   (end_el.get('datetime') or end_el.get_text(strip=True)) if end_el else '',
            'location':  loc_text,
            'event_url': href,
            'method':    'microdata',
        })
    return events

def extract_ldjson(soup, page_url):
    events = []
    for tag in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(tag.string)
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get('@type') == 'WebPage':
                    items = item.get('@graph', [])
                for it in (items if isinstance(items, list) else [item]):
                    if not isinstance(it, dict):
                        continue
                    if it.get('@type') not in ('Event','SocialEvent','Festival','MusicEvent','TheaterEvent','EducationEvent'):
                        continue
                    loc = it.get('location', {})
                    if isinstance(loc, list):
                        loc = loc[0] if loc else {}
                    loc_name = loc.get('name', '') if isinstance(loc, dict) else ''
                    addr = loc.get('address', '') if isinstance(loc, dict) else ''
                    if isinstance(addr, dict):
                        addr = ', '.join(filter(None, [addr.get('streetAddress'), addr.get('addressLocality'), addr.get('addressRegion')]))
                    loc_text = f"{loc_name} {addr}".strip()
                    href = it.get('url', it.get('@id', ''))
                    events.append({
                        'name':      it.get('name', '').strip(),
                        'startDate': it.get('startDate', ''),
                        'endDate':   it.get('endDate', ''),
                        'location':  loc_text,
                        'event_url': href,
                        'method':    'ld+json',
                    })
        except Exception:
            continue
    return events

# ── resume helpers ─────────────────────────────────────────────────────────────

def already_done(filepath, field='GEOID'):
    done = set()
    try:
        with open(filepath, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done.add(row[field])
    except FileNotFoundError:
        pass
    return done

# ── main ───────────────────────────────────────────────────────────────────────

def main():
    # load only /calendar URLs, one per city
    seen_geo = set()
    rows = []
    with open(INPUT, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if '/calendar' in row['page_url'].lower() and row['GEOID'] not in seen_geo:
                seen_geo.add(row['GEOID'])
                rows.append(row)

    print(f"{len(rows)} cities with /calendar URLs")

    done_events   = already_done(OUTPUT)
    done_nosignal = already_done(NO_SIGNAL)
    done = done_events | done_nosignal

    events_new   = len(done_events) > 0
    nosignal_new = len(done_nosignal) > 0

    events_f   = open(OUTPUT,    'a', newline='', encoding='utf-8')
    nosignal_f = open(NO_SIGNAL, 'a', newline='', encoding='utf-8')
    events_w   = csv.DictWriter(events_f,   fieldnames=OUTPUT_FIELDS)
    nosignal_w = csv.DictWriter(nosignal_f, fieldnames=NO_SIG_FIELDS)

    if not events_new:
        events_w.writeheader()
    if not nosignal_new:
        nosignal_w.writeheader()

    total_events = 0
    total_nosig  = 0

    for i, row in enumerate(rows):
        if row['GEOID'] in done:
            continue

        city = f"{row['MUNICIPALITY']}, {row['STATE']}"
        url  = row['page_url']

        # fix missing scheme
        if url and not url.startswith('http'):
            url = 'https://' + url

        print(f"[{i+1}/{len(rows)}] {city}")

        try:
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
            status = r.status_code
            if status != 200:
                print(f"  HTTP {status} — flagging")
                nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': f'HTTP {status}'})
                nosignal_f.flush()
                total_nosig += 1
                time.sleep(DELAY)
                continue

            soup   = BeautifulSoup(r.text, 'html.parser')
            events = extract_microdata(soup, url)
            if not events:
                events = extract_ldjson(soup, url)

            if events:
                for e in events:
                    events_w.writerow({
                        'GEOID':        row['GEOID'],
                        'MUNICIPALITY': row['MUNICIPALITY'],
                        'STATE':        row['STATE'],
                        'page_url':     url,
                        **e,
                    })
                events_f.flush()
                print(f"  ✓ {len(events)} events ({events[0]['method']})")
                total_events += len(events)
            else:
                nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': 'no_signal'})
                nosignal_f.flush()
                print(f"  — no signal")
                total_nosig += 1

        except Exception as e:
            nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': f'error: {e}'})
            nosignal_f.flush()
            print(f"  ERROR: {e}")
            total_nosig += 1

        time.sleep(DELAY)

    events_f.close()
    nosignal_f.close()
    print(f"\nDone. {total_events} events across cities. {total_nosig} cities flagged with no signal.")
    print(f"Results → {OUTPUT}")
    print(f"No signal → {NO_SIGNAL}")

if __name__ == '__main__':
    main()
