# PromptCI

CI-style evaluation harness for LLM prompts. Run a prompt version against a golden dataset, compare it with the previous version, and see which cases improved or regressed.

**Task under test:** support-ticket classification (billing / technical / account / shipping / other), including Hinglish tickets, typos, multi-issue tickets and a prompt-injection case.

## Results (golden set, 52 cases, 3 runs per case, majority vote, temperature 0)

| Metric | v1 (basic) | v2 (definitions + rules + examples) |
|---|---|---|
| Accuracy | 94.2% (49/52) | 98.1% (51/52) |
| Output stability across runs | 92.3% | 100% |
| Input tokens (52 cases x 3 runs) | 8.4k | 55.7k (~6.6x) |

- Improved: #34, #47, #50. Regressed: #45.
- Holdout set (12 unseen cases): TBD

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

## Usage
```
pip install -r requirements.txt
# add GEMINI_API_KEY and MODEL_NAME to a .env file
python check_dataset.py data/golden.json
python run_eval.py prompts/v2.txt data/golden.json 3
python compare.py results/<v1 result>.json results/<v2 result>.json
```