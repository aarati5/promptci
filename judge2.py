import json, re, sys
from pathlib import Path
from src.llm import call_llm
from summ_utils import load_items

MAX_SENTENCES = 2
MAX_WORDS = 40

JUDGE_PROMPT = """You are a strict QA reviewer for customer support ticket summaries.

You get a TICKET, a KEY DETAIL that must appear in the summary, and a SUMMARY.
Check ONLY these two things (length is checked elsewhere, ignore it):
1. The summary contains nothing that is not in the ticket (no invented facts, no wrong numbers).
2. The KEY DETAIL appears in the summary and is correct (a translation or equivalent wording is fine).

If either is false, or you are unsure, answer fail. Otherwise answer pass.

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

def length_ok(s):
    sentences = [x for x in re.split(r"(?<=[.!?])\s+", s.strip()) if x]
    return len(sentences) <= MAX_SENTENCES and len(s.split()) <= MAX_WORDS

def main(tag="j2"):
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
        jv = r.get("verdict", "").strip().lower() if r else "invalid"
        if jv not in ("pass", "fail"):
            jv = "invalid"
        lok = length_ok(it["summary"])
        verdict = "pass" if (jv == "pass" and lok) else ("invalid" if jv == "invalid" else "fail")
        reason = (r or {}).get("reason", o["text"][:100])
        if not lok:
            reason = "LENGTH (code check). " + reason
        out[it["key"]] = {"verdict": verdict, "judge_verdict": jv,
                          "length_ok": lok, "reason": reason}
        print(f"[{n}/{len(items)}] {it['key']} -> {verdict}")
    path = Path("results") / f"judge_{tag}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {path}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "j2")