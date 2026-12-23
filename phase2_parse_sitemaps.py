"""
Phase 2 — Parse sitemaps, filter by keywords, split into events and legal CSVs
Citation: Cai, M., Huang, H., & Decaminada, T. (2023). Local data at a national scale:
Introducing a dataset of official municipal websites in the United States for text-based
analytics. Environment and Planning B: Urban Analytics and City Science, 50(7), 1988-1993.
https://doi.org/10.1177/23998083231190961
"""

import csv
import time
import gzip
import requests
import xml.etree.ElementTree as ET
from io import BytesIO

INPUT_FILE = 'sitemap_status.csv'
EVENTS_FILE = 'sitemap_urls_events.csv'
LEGAL_FILE = 'sitemap_urls_legal.csv'

EVENTS_KEYWORDS = [
    '/calendar',
    '/events',
    'monthly-events',
    'monthly-calendar',
    'events-calendar',
    'community-calendar',
    'special-events',
    'upcoming-events',
    'city-events',
]


LEGAL_KEYWORDS = [
    'ordinance', 'ordinances', 'municipal-code', 'city-code', 'code',
    'laws', 'legal', 'prohibited', 'regulation', 'regulations',
    'statute', 'statutes', 'chapter', 'title', 'section'
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; MissionMischief-Crawler/1.0; +https://missionmischief.online)'
}

def matches(url, keywords):
    url_lower = url.lower()
    return any(kw in url_lower for kw in keywords)

def fetch_sitemap(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if r.status_code != 200:
            return []
        content = r.content
        if url.endswith('.gz'):
            content = gzip.decompress(content)
        return parse_sitemap_xml(content, url)
    except Exception as e:
        print(f'  ERROR fetching {url}: {e}')
        return []

def parse_sitemap_xml(content, source_url):
    urls = []
    try:
        root = ET.fromstring(content)
        ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

        # sitemap index — recurse into child sitemaps
        for sitemap in root.findall('sm:sitemap', ns):
            loc = sitemap.find('sm:loc', ns)
            if loc is not None and loc.text:
                child_urls = fetch_sitemap(loc.text.strip())
                urls.extend(child_urls)
                time.sleep(0.3)

        # regular sitemap — collect urls
        for url_el in root.findall('sm:url', ns):
            loc = url_el.find('sm:loc', ns)
            if loc is not None and loc.text:
                urls.append(loc.text.strip())

    except ET.ParseError as e:
        print(f'  XML parse error for {source_url}: {e}')

    return urls

def already_done(filepath):
    done = set()
    try:
        with open(filepath, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done.add(row['GEOID'])
    except FileNotFoundError:
        pass
    return done

def main():
    rows = []
    with open(INPUT_FILE, newline='', encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['has_sitemap'] == 'True' and r['sitemap_url']]

    print(f'{len(rows)} cities with sitemaps to process')

    done_events = already_done(EVENTS_FILE)
    done_legal = already_done(LEGAL_FILE)
    done = done_events | done_legal

    events_exists = len(done_events) > 0
    legal_exists = len(done_legal) > 0

    events_out = open(EVENTS_FILE, 'a', newline='', encoding='utf-8')
    legal_out = open(LEGAL_FILE, 'a', newline='', encoding='utf-8')
    events_writer = csv.writer(events_out)
    legal_writer = csv.writer(legal_out)

    if not events_exists:
        events_writer.writerow(['GEOID', 'MUNICIPALITY', 'STATE', 'WEBSITE_URL', 'page_url'])
    if not legal_exists:
        legal_writer.writerow(['GEOID', 'MUNICIPALITY', 'STATE', 'WEBSITE_URL', 'page_url'])

    for i, row in enumerate(rows):
        if row['GEOID'] in done:
            continue

        print(f"[{i+1}/{len(rows)}] {row['MUNICIPALITY']}, {row['STATE']}")
        urls = fetch_sitemap(row['sitemap_url'])
        print(f'  {len(urls)} urls found')

        event_count = 0
        legal_count = 0
        from urllib.parse import urlparse
        candidates = []
        for url in urls:
            if matches(url, EVENTS_KEYWORDS):
                path = urlparse(url).path.rstrip('/')
                depth = len([p for p in path.split('/') if p])
                candidates.append((depth, url))
            if matches(url, LEGAL_KEYWORDS):
                legal_writer.writerow([row['GEOID'], row['MUNICIPALITY'], row['STATE'], row['WEBSITE_URL'], url])
                legal_count += 1
        candidates.sort(key=lambda x: x[0])
        seen = set()
        for depth, url in candidates:
            if event_count >= 4:
                break
            path = urlparse(url).path.rstrip('/')
            prefix = '/'.join(path.split('/')[:2])
            if prefix not in seen:
                seen.add(prefix)
                events_writer.writerow([row['GEOID'], row['MUNICIPALITY'], row['STATE'], row['WEBSITE_URL'], url])
                event_count += 1

        print(f'  → {event_count} event urls, {legal_count} legal urls')

        events_out.flush()
        legal_out.flush()
        time.sleep(0.5)

    events_out.close()
    legal_out.close()
    print(f'Done. Results in {EVENTS_FILE} and {LEGAL_FILE}')

if __name__ == '__main__':
    main()
