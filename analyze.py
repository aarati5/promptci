import json, sys
from pathlib import Path

tag = sys.argv[1] if len(sys.argv) > 1 else "j1"
h = json.loads(Path("data/human_labels.json").read_text(encoding="utf-8"))
j = json.loads(Path(f"results/judge_{tag}.json").read_text(encoding="utf-8"))
items = {i["key"]: i for i in __import__("summ_utils").load_items()}

def report(name, keys):
    n = len(keys)
    if n == 0:
        return
    hp_jp = sum(h[k] == "pass" and j[k]["verdict"] == "pass" for k in keys)
    hp_jf = sum(h[k] == "pass" and j[k]["verdict"] != "pass" for k in keys)
    hf_jp = sum(h[k] == "fail" and j[k]["verdict"] == "pass" for k in keys)
    hf_jf = sum(h[k] == "fail" and j[k]["verdict"] == "fail" for k in keys)
    agree = hp_jp + hf_jf
    po = agree / n
    hp, hf = hp_jp + hp_jf, hf_jp + hf_jf
    jp, jf = hp_jp + hf_jp, hp_jf + hf_jf
    pe = (hp * jp + hf * jf) / (n * n)
    kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    print(f"\n== {name} (n={n}) ==")
    print(f"Agreement: {agree}/{n} = {po:.1%} | Cohen's kappa: {kappa:.2f}")
    print(f"  human pass / judge pass: {hp_jp}")
    print(f"  human pass / judge fail: {hp_jf}   (judge too strict)")
    print(f"  human fail / judge pass: {hf_jp}   (judge too lenient)")
    print(f"  human fail / judge fail: {hf_jf}")

keys = [k for k in h if k in j]
report("ALL", keys)
report("NATURAL only (s1 + s2)", [k for k in keys if not k.startswith("neg:")])
report("SYNTHETIC only (neg)", [k for k in keys if k.startswith("neg:")])
print("\nInvalid judge outputs:", sum(j[k]["verdict"] == "invalid" for k in keys))

print("\n== DISAGREEMENTS ==")
for k in keys:
    if h[k] != j[k]["verdict"]:
        print(f"\n{k}: human={h[k]} judge={j[k]['verdict']}")
        print("  KEY    :", items[k]["must_include"])
        print("  SUMMARY:", items[k]["summary"])
        print("  JUDGE  :", j[k]["reason"])