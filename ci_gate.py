import json, sys, time
from pathlib import Path
from run_eval import parse
from src.llm import call_llm

# Small smoke subset of the golden set (15 cases) to stay inside free API quota
SMOKE_IDS = [2, 5, 12, 20, 27, 33, 34, 40, 43, 45, 47, 48, 50, 51, 52]

def main(prompt_file, threshold):
    template = Path(prompt_file).read_text(encoding="utf-8")
    if "{ticket}" not in template:
        sys.exit(f"{prompt_file} is empty or has no {{ticket}} placeholder. Gate cannot run.")
    golden = json.loads(Path("data/golden.json").read_text(encoding="utf-8"))
    cases = [c for c in golden if c["id"] in SMOKE_IDS]
    correct = 0
    for c in cases:
        o = call_llm(template.replace("{ticket}", c["input"]))
        if not o["text"]:
            sys.exit("API call failed (quota?). Gate could not run.")
        parsed = parse(o["text"])
        pred = parsed.get("category") if parsed and "category" in parsed else None
        ok = pred == c["expected"]
        correct += ok
        print(f"{'PASS' if ok else 'FAIL'} #{c['id']} expected={c['expected']} got={pred}")
        time.sleep(1)
    acc = correct / len(cases)
    print(f"\nSmoke accuracy: {correct}/{len(cases)} = {acc:.1%} (threshold {threshold:.0%})")
    if acc < threshold:
        print("GATE FAILED: prompt quality dropped below threshold")
        sys.exit(1)
    print("GATE PASSED")

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))