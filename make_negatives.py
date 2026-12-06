import json, re
from pathlib import Path
from summ_utils import clean

rows = json.loads(Path("results/summaries_sum_s1.json").read_text(encoding="utf-8"))
kinds = ["wrong_detail", "invented_fact", "missing_detail"]
HALLU = " The customer also reports a penalty fee was charged and a manager promised a callback."

def shift_digits(s):
    return re.sub(r"\d", lambda m: str((int(m.group()) + 3) % 10), s)

out = []
for n, r in enumerate(rows[:12]):
    kind = kinds[n % 3]
    s, mi = clean(r["summary"]), r["must_include"]
    if kind == "wrong_detail" and mi in s and re.search(r"\d", mi):
        s = s.replace(mi, shift_digits(mi))
    elif kind == "missing_detail" and mi in s:
        s = s.replace(mi, "the item")
    else:
        kind = "invented_fact"
        s = s + HALLU
    out.append({"id": r["id"], "input": r["input"], "must_include": mi,
                "kind": kind, "summary": s})

Path("results/summaries_neg.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Saved {len(out)} synthetic bad summaries")