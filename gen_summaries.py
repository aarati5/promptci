import json, sys
from pathlib import Path
from src.llm import call_llm

def main(prompt_file):
    template = Path(prompt_file).read_text(encoding="utf-8")
    if "{ticket}" not in template:
        sys.exit(f"{prompt_file} is empty or has no {{ticket}} placeholder.")
    cases = json.loads(Path("data/summarize.json").read_text(encoding="utf-8"))
    out = []
    for c in cases:
        o = call_llm(template.replace("{ticket}", c["input"]))
        if not o["text"]:
            sys.exit("API call failed (quota?). Stopping without saving.")
        summary = o["text"].strip()
        out.append({"id": c["id"], "input": c["input"], "must_include": c["must_include"],
                    "prompt": prompt_file, "summary": summary})
        print(f"#{c['id']}: {summary}")
    path = Path("results") / f"summaries_{Path(prompt_file).stem}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {path}")

if __name__ == "__main__":
    main(sys.argv[1])