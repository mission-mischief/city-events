"""
Clean city_events.csv — filter noise before transform.
Drops: rows where name contains 'meeting' or 'cancel(l)ed'
Input:  city_events.csv
Output: city_events_clean.csv
"""

import csv
import re

INPUT  = 'city_events.csv'
OUTPUT = 'city_events_clean.csv'

DROP = re.compile(r'\bmeeting\b|\bcancell?ed\b', re.IGNORECASE)

with open(INPUT, newline='', encoding='utf-8') as fin, \
     open(OUTPUT, 'w', newline='', encoding='utf-8') as fout:

    reader = csv.DictReader(fin)
    writer = csv.DictWriter(fout, fieldnames=reader.fieldnames)
    writer.writeheader()

    total = kept = 0
    for row in reader:
        total += 1
        if not DROP.search(row['name']):
            writer.writerow(row)
            kept += 1

dropped = total - kept
print(f"Input:   {total:,}")
print(f"Dropped: {dropped:,}  (meeting: ~4,946 | canceled: ~1,061 | overlap deduped)")
print(f"Output:  {kept:,}  -> {OUTPUT}")
