import json
from collections import Counter

VALID = {"billing", "technical", "account", "shipping", "other"}
data = json.load(open("data/golden.json", encoding="utf-8"))

ids = [c["id"] for c in data]
assert len(ids) == len(set(ids)), "Duplicate ids!"
bad = [c["id"] for c in data if c["expected"] not in VALID]
assert not bad, f"Invalid expected labels in ids: {bad}"

print(f"Total cases: {len(data)}")
for k, v in Counter(c["expected"] for c in data).items():
    print(f"  {k}: {v}")
print("Dataset OK")