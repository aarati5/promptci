import json
from pathlib import Path
from summ_utils import load_items

items = load_items()
path = Path("data/human_labels.json")
labels = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

todo = [i for i in items if i["key"] not in labels]
print(f"{len(labels)} done, {len(todo)} left. p = pass, f = fail, q = quit and save.\n")
for it in todo:
    print("-" * 70)
    print(f"[{len(labels) + 1}/{len(items)}]")
    print("TICKET    :", it["input"])
    print("KEY DETAIL:", it["must_include"])
    print("SUMMARY   :", it["summary"])
    while True:
        a = input("p / f / q > ").strip().lower()
        if a in ("p", "f", "q"):
            break
    if a == "q":
        break
    labels[it["key"]] = "pass" if a == "p" else "fail"
    path.write_text(json.dumps(labels, indent=2), encoding="utf-8")

print(f"\nSaved {len(labels)} labels to {path}")
if len(labels) == len(items):
    for tag in ["s1", "s2", "neg"]:
        vals = [v for k, v in labels.items() if k.startswith(tag + ":")]
        print(tag, "pass:", vals.count("pass"), "of", len(vals))