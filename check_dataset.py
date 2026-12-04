import json, sys
from collections import Counter

path = sys.argv[1] if len(sys.argv) > 1 else "data/golden.json"
VALID = {"billing", "technical", "account", "shipping", "other"}
data = json.load(open(path, encoding="utf-8"))

ids = [c["id"] for c in data]
assert len(ids) == len(set(ids)), "Duplicate ids!"
bad = [c["id"] for c in data if c["expected"] not in VALID]
assert not bad, f"Invalid expected labels in ids: {bad}"
empty = [c["id"] for c in data if c["input"].strip() in ("", "...")]
assert not empty, f"Unfilled input in ids: {empty}"

print(f"{path}: {len(data)} cases")
for k, v in Counter(c["expected"] for c in data).items():
    print(f"  {k}: {v}")
print("Dataset OK")