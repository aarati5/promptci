import json, re, sys, time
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

def main(prompt_file, dataset="data/golden.json"):
    template = Path(prompt_file).read_text(encoding="utf-8")
    cases = json.loads(Path(dataset).read_text(encoding="utf-8"))
    results, correct, valid = [], 0, 0
    for c in cases:
        o = call_llm(template.replace("{ticket}", c["input"]))
        parsed = parse(o["text"])
        is_valid = parsed is not None and "category" in parsed
        pred = parsed.get("category") if is_valid else None
        ok = pred == c["expected"]
        correct += ok
        valid += is_valid
        results.append({"id": c["id"], "input": c["input"], "expected": c["expected"],
                        "predicted": pred, "ok": ok, "json_valid": is_valid,
                        "latency": o["latency"], "in_tokens": o["in_tokens"],
                        "out_tokens": o["out_tokens"], "raw": o["text"]})
        print(f"{'PASS' if ok else 'FAIL'} #{c['id']} expected={c['expected']} got={pred} ({o['latency']}s)")
        time.sleep(1)

    n = len(cases)
    lat = sorted(r["latency"] for r in results)
    summary = {
        "accuracy": correct / n,
        "json_valid_rate": valid / n,
        "avg_latency": round(sum(lat) / n, 3),
        "p95_latency": lat[int(0.95 * (n - 1))],
        "total_in_tokens": sum(r["in_tokens"] for r in results),
        "total_out_tokens": sum(r["out_tokens"] for r in results),
    }
    print("\n", json.dumps(summary, indent=2))
    out = Path("results") / f"{Path(prompt_file).stem}_{Path(dataset).stem}_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps({"prompt": prompt_file, "model": MODEL, **summary,
                               "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {out}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data/golden.json")