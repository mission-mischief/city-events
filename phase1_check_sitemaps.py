"""
Phase 1 — Check each municipal website for a sitemap
Citation: Cai, M., Huang, H., & Decaminada, T. (2023). Local data at a national scale:
Introducing a dataset of official municipal websites in the United States for text-based
analytics. Environment and Planning B: Urban Analytics and City Science, 50(7), 1988-1993.
https://doi.org/10.1177/23998083231190961
"""

import csv
import time
import os
import requests
from urllib.parse import urljoin, urlparse

INPUT_FILE = 'UScityURL.csv'
OUTPUT_FILE = 'sitemap_status.csv'
CHECKPOINT_EVERY = 100

SITEMAP_PATHS = [
    'sitemap.xml',
    'sitemap_index.xml',
    'sitemap-index.xml',
    'sitemap/sitemap.xml',
    'sitemap.xml.gz',
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; MissionMischief-Crawler/1.0; +https://missionmischief.online)'
}

def normalize_url(url):
    if not url:
        return None
    url = url.strip()
    if not url.startswith('http'):
        url = 'https://' + url
    if not url.endswith('/'):
        url += '/'
    return url

def check_sitemap(base_url):
    for path in SITEMAP_PATHS:
        url = urljoin(base_url, path)
        try:
            r = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
            if r.status_code == 200 and ('xml' in r.headers.get('content-type', '') or r.text.strip().startswith('<')):
                return True, url
        except Exception:
            continue
    return False, None

def already_done():
    done = set()
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done.add(row['GEOID'])
    return done

def main():
    rows = []
    with open(INPUT_FILE, newline='', encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['WEBSITE_AVAILABLE'] == '1' and r['WEBSITE_URL']]

    done = already_done()
    remaining = [r for r in rows if r['GEOID'] not in done]
    print(f'{len(done)} already done, {len(remaining)} remaining')

    write_header = not os.path.exists(OUTPUT_FILE)
    out = open(OUTPUT_FILE, 'a', newline='', encoding='utf-8')
    writer = csv.writer(out)
    if write_header:
        writer.writerow(['GEOID', 'MUNICIPALITY', 'STATE', 'WEBSITE_URL', 'has_sitemap', 'sitemap_url'])

    for i, row in enumerate(remaining):
        base_url = normalize_url(row['WEBSITE_URL'])
        has_sitemap, sitemap_url = check_sitemap(base_url)
        writer.writerow([
            row['GEOID'],
            row['MUNICIPALITY'],
            row['STATE'],
            base_url,
            has_sitemap,
            sitemap_url or ''
        ])

        status = '✓' if has_sitemap else '✗'
        print(f"[{i+1}/{len(remaining)}] {status} {row['MUNICIPALITY']}, {row['STATE']}")

        if (i + 1) % CHECKPOINT_EVERY == 0:
            out.flush()
            print(f'--- checkpoint saved ({i+1} processed) ---')

        time.sleep(0.5)

    out.close()
    print(f'Done. Results in {OUTPUT_FILE}')

if __name__ == '__main__':
    main()
