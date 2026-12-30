#!/usr/bin/env python3

import csv
import json
import sys

csv_file = sys.argv[1]

with open(csv_file, newline="", encoding="utf-8") as f:
    records = list(csv.DictReader(f))

print(json.dumps(records))
