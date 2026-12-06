import json, re, sys
from pathlib import Path
from src.llm import call_llm
from summ_utils import load_items

JUDGE_PROMPT = """You are a strict QA reviewer for customer support ticket summaries.

You get a TICKET, a KEY DETAIL that must appear in the summary, and a SUMMARY.
Decide pass or fail.

PASS only if ALL of these are true:
1. The summary contains nothing that is not in the ticket (no invented facts, no wrong numbers).
2. The KEY DETAIL appears in the summary and is correct (a translation or equivalent wording is fine).
3. The summary is at most 2 short sentences and the main problem is clear.

If any of these is false, or you are unsure, answer fail.

Reply ONLY with JSON like {"verdict": "pass", "reason": "one short sentence"}.

TICKET: {ticket}
KEY DETAIL: {key_detail}
SUMMARY: {summary}
"""

def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group())
    except json.JSONDecodeError:
        return None

def main(tag="j1"):
    items = load_items()
    out = {}
    for n, it in enumerate(items, 1):
        p = (JUDGE_PROMPT.replace("{ticket}", it["input"])
                         .replace("{key_detail}", it["must_include"])
                         .replace("{summary}", it["summary"]))
        o = call_llm(p)
        if not o["text"]:
            sys.exit("API call failed (quota?). Stopping without saving.")
        r = parse(o["text"])
        verdict = r.get("verdict", "").strip().lower() if r else "invalid"
        if verdict not in ("pass", "fail"):
            verdict = "invalid"
        out[it["key"]] = {"verdict": verdict, "reason": (r or {}).get("reason", o["text"][:100])}
        print(f"[{n}/{len(items)}] {it['key']} -> {verdict}")
    path = Path("results") / f"judge_{tag}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {path}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "j1")