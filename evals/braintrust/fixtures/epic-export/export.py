import csv
import json
from pathlib import Path
import sys

source = sys.argv[1]
pages = json.load(sys.stdin) if source == "-" else json.loads(Path(source).read_text(encoding="utf-8"))
writer = csv.DictWriter(sys.stdout, fieldnames=["id", "name"], lineterminator="\n")
writer.writeheader()
for page in pages:
    writer.writerows(page)
