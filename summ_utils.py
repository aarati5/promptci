import json, random, re
from pathlib import Path

def clean(text):
    return re.sub(r"^\s*\*\*Summary:\*\*\s*", "", text).strip()

def load_items():
    items = []
    sources = [("s1", "results/summaries_sum_s1.json"),
               ("s2", "results/summaries_sum_s2.json"),
               ("neg", "results/summaries_neg.json")]
    for tag, fname in sources:
        p = Path(fname)
        if not p.exists():
            continue
        for r in json.loads(p.read_text(encoding="utf-8")):
            items.append({"key": f"{tag}:{r['id']}", "tag": tag, "id": r["id"],
                          "input": r["input"], "must_include": r["must_include"],
                          "summary": clean(r["summary"])})
    random.Random(42).shuffle(items)
    return items