# PromptCI

**Live dashboard:** https://promptci-ctjraep2baobqeazepzzfy.streamlit.app/ (free tier, may take a few seconds to wake up)

![Dashboard](docs/dashboard.png)

CI-style evaluation harness for LLM prompts. Run a prompt version against a golden dataset, compare it with the previous version, and see which cases improved or regressed.

**Task under test:** support-ticket classification (billing / technical / account / shipping / other), including Hinglish tickets, typos, multi-issue tickets and a prompt-injection case.

## How it works

```mermaid
flowchart LR
    P["prompts/*.txt<br/>v1, v2, production"] --> R
    D["data/golden.json<br/>data/holdout.json"] --> R
    R["run_eval.py<br/>3 runs per case, temperature 0,<br/>majority vote"] --> L["Gemini API"]
    L --> R
    R --> O["results/*.json<br/>accuracy, stability, tokens, latency"]
    O --> C["compare.py<br/>improved vs regressed cases"]
    O --> S["Streamlit dashboard"]
    PR["Pull request that changes<br/>prompts/production.txt"] --> A["GitHub Actions<br/>ci_gate.py, 15-case smoke set"]
    A --> L
    A --> G{"Accuracy 90% or more?"}
    G -- yes --> OK["Check passes"]
    G -- no --> X["Check fails, PR blocked"]
```

Judge calibration for the summarization task:

```mermaid
flowchart LR
    T["data/summarize.json<br/>20 tickets"] --> GS["gen_summaries.py<br/>2 summarizer prompts"]
    GS --> SM["40 real summaries"]
    SM --> ALL["52 summaries"]
    NG["make_negatives.py<br/>12 bad on purpose"] --> ALL
    ALL --> H["label.py<br/>my pass/fail labels"]
    ALL --> J["judge.py (j1) and judge2.py (j2)<br/>LLM judge, j2 adds a code length check"]
    H --> AN["analyze.py<br/>agreement and kappa"]
    J --> AN
```

## Results (golden set, 52 cases, 3 runs per case, majority vote, temperature 0)

| Metric | v1 (basic) | v2 (definitions + rules + examples) |
|---|---|---|
| Accuracy | 94.2% (49/52) | 98.1% (51/52) |
| Output stability across runs | 92.3% | 100% |
| Input tokens (52 cases x 3 runs) | 8.4k | 55.7k (~6.6x) |

- Improved: #34, #47, #50. Regressed: #45.
- Holdout set (12 cases, 3 runs, majority vote): v1 83.3% (10/12), v2 83.3% (10/12). v2 fixed #9 and #10 but broke #5 and #8.

## Key finding: the v2 gain did not generalize
On the golden set v2 improved accuracy from 94.2% to 98.1%. On the unseen holdout set both versions scored 83.3%. v2's rules were written after looking at golden-set failures, so golden acts as a dev set and its score overstates real performance.

Error analysis: v2 rule 2 ("page/button not working is technical") over-fires. Golden #45 and holdout #5 and #8 are all tickets that mention both money and a screen problem, where the expected label is billing but v2 returns technical. A v3 should narrow that rule and be evaluated on a fresh holdout set, because this holdout has now been used.

## LLM-judge calibration (summarization task)
Task: summarize 20 support tickets with two prompts (a strict one-sentence prompt and a vague one). I labeled 52 summaries pass/fail myself against a written rubric (no invented facts, key detail present, at most 2 short sentences). 12 of them are synthetic bad summaries (wrong number, invented fact, missing detail) so the set has clear fails. Judges never saw my labels.

| Judge | All (n=52) | Natural only (n=40) | Natural human-fails caught |
|---|---|---|---|
| j1: LLM judges everything | 88.5% agreement, kappa 0.73 | 85.0%, kappa 0.17 | 1 of 3 |
| j2: LLM judges faithfulness, code checks length | 86.5%, kappa 0.68 | 82.5%, kappa -0.09 | 0 of 3 |

Findings:
- Both judges caught all 12 synthetic bad summaries, so they are reliable for gross errors (wrong numbers, invented facts).
- On natural summaries neither judge caught my subtle fails, and only 3 of 40 natural summaries were failed by me, so kappa is unstable here.
- j1 miscounted sentences, so I moved the length check into code (j2). Agreement did not improve: 3 of j2's 4 disagreements are 3-sentence summaries that I had passed, i.e. my own labels were not fully consistent with my rubric.
- Takeaway: an LLM judge is useful as a screen for gross errors, not as a replacement for human review of subtle quality. With a single labeler there is no inter-rater baseline.

## CI gate (GitHub Actions)
`ci_gate.py` runs a 15-case smoke subset of the golden set (the hardest cases) against `prompts/production.txt` on every pull request that touches the prompt or the dataset. If accuracy drops below 90%, the check fails and the PR is blocked.

| Pull request | Result |
|---|---|
| Production prompt = v2 | 14/15 = 93.3%, gate passed |
| PR that replaces it with v1 | 12/15 = 80.0%, gate failed |

![Gate passed](docs/ci-pass-logs.png)
![Failing PR check](docs/ci-fail-pr.png)
![Gate failed logs](docs/ci-fail-logs.png)

## Known failure
Case #45, "Refund nhi mila aur app crash ho rahi hai", is labelled `billing` but v2 returns `technical`. This is a real conflict between the "first blocking issue" rule and the "page/button not working is technical" rule. I did not patch the prompt for one case, to avoid overfitting.

## Labeling rules
1. Multiple issues: label by the issue that blocks the user first.
2. App/website not working: technical.
3. Money, refund, invoice: billing.
4. Login, profile, security: account.
5. Everything else, including prompt injection and spam with no real issue: other.
Wrong or different item received: shipping.

## Method notes
- Temperature 0, but single runs still flipped on some cases, so results use 3 runs with majority vote and a stability metric.
- v2 rules were written after looking at golden-set failures, so golden is a dev set. The holdout set is only run once, at the end.
- The holdout set is slightly contaminated: I saw its first draft before writing v2. Treat it as supporting evidence, not proof.

## Limitations
- Small dataset (52 + 12 cases), single task, single model (gemini-3.5-flash-lite).
- v2 costs ~6.6x more input tokens per request than v1.
- The 15-case smoke gate is noisy: the same v1 prompt scored 8/15 locally and 12/15 in CI on different runs. A larger smoke set or multi-run voting would make the gate more stable.

## Usage
```
pip install -r requirements.txt
# add GEMINI_API_KEY and MODEL_NAME to a .env file
python check_dataset.py data/golden.json
python run_eval.py prompts/v2.txt data/golden.json 3
python compare.py results/<v1 result>.json results/<v2 result>.json
```

Run the tests (no API key needed): `python -m pytest -q`. They check dataset validity, that the holdout set does not overlap the golden set, that every prompt file is non-empty and has a `{ticket}` placeholder, and the output parser.