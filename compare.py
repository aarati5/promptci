import json, sys

def load(p):
    return json.load(open(p, encoding="utf-8"))

a, b = load(sys.argv[1]), load(sys.argv[2])
ra = {r["id"]: r for r in a["results"]}
rb = {r["id"]: r for r in b["results"]}

improved = [i for i in ra if i in rb and not ra[i]["ok"] and rb[i]["ok"]]
regressed = [i for i in ra if i in rb and ra[i]["ok"] and not rb[i]["ok"]]

print(f"{a['prompt']}: {a['accuracy']:.1%}  ->  {b['prompt']}: {b['accuracy']:.1%}")
for k in ["json_valid_rate", "avg_latency", "p95_latency", "total_in_tokens"]:
    print(f"{k}: {a.get(k)} -> {b.get(k)}")
print(f"Improved ({len(improved)}): {improved}")
print(f"Regressed ({len(regressed)}): {regressed}")
for i in regressed:
    print(f"  #{i} '{rb[i]['input']}' expected={rb[i]['expected']} got={rb[i]['predicted']}")