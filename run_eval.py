import json, re, sys, time
from collections import Counter
from datetime import datetime
from pathlib import Path
from src.llm import call_llm, MODEL

def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group())
    except json.JSONDecodeError:
        return None

def main(prompt_file, dataset="data/golden.json", runs=1):
    template = Path(prompt_file).read_text(encoding="utf-8")
    cases = json.loads(Path(dataset).read_text(encoding="utf-8"))
    results, correct, valid, stable = [], 0, 0, 0
    for c in cases:
        votes, lats, tin, tout, raws = [], [], 0, 0, []
        for _ in range(runs):
            o = call_llm(template.replace("{ticket}", c["input"]))
            if not o["text"]:
                sys.exit("API call failed (quota?). Stopping without saving partial results.")
            parsed = parse(o["text"])
            pred = parsed.get("category") if parsed and "category" in parsed else None
            votes.append(pred)
            lats.append(o["latency"])
            tin += o["in_tokens"]
            tout += o["out_tokens"]
            raws.append(o["text"])
            time.sleep(1)
        pred = Counter(votes).most_common(1)[0][0]
        is_valid = pred is not None
        ok = pred == c["expected"]
        is_stable = len(set(votes)) == 1
        correct += ok
        valid += is_valid
        stable += is_stable
        results.append({"id": c["id"], "input": c["input"], "expected": c["expected"],
                        "predicted": pred, "ok": ok, "json_valid": is_valid,
                        "votes": votes, "stable": is_stable,
                        "latency": round(sum(lats) / len(lats), 3),
                        "in_tokens": tin, "out_tokens": tout, "raw": raws[0]})
        flag = "" if is_stable else f"  UNSTABLE {votes}"
        print(f"{'PASS' if ok else 'FAIL'} #{c['id']} expected={c['expected']} got={pred}{flag}")

    n = len(cases)
    lat = sorted(r["latency"] for r in results)
    summary = {
        "accuracy": correct / n,
        "json_valid_rate": valid / n,
        "stability": stable / n,
        "runs_per_case": runs,
        "avg_latency": round(sum(lat) / n, 3),
        "p95_latency": lat[int(0.95 * (n - 1))],
        "total_in_tokens": sum(r["in_tokens"] for r in results),
        "total_out_tokens": sum(r["out_tokens"] for r in results),
    }
    print("\n", json.dumps(summary, indent=2))
    out = Path("results") / f"{Path(prompt_file).stem}_{Path(dataset).stem}_r{runs}_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps({"prompt": prompt_file, "model": MODEL, **summary,
                               "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {out}")

if __name__ == "__main__":
    ds = sys.argv[2] if len(sys.argv) > 2 else "data/golden.json"
    r = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    main(sys.argv[1], ds, r)