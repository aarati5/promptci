import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
V1_COLOR, V2_COLOR = "#9AA5B1", "#3A59D1"

st.set_page_config(page_title="PromptCI", layout="centered")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Instrument+Sans:wght@400;500;600&display=swap');
.stApp, .stMarkdown, .stMarkdown p, .stMarkdown li, [data-baseweb="tab"] {
    font-family: 'Instrument Sans', system-ui, sans-serif;
}
.block-container { max-width: 1040px; padding-top: 2.6rem; padding-bottom: 4rem; }
#MainMenu, footer { visibility: hidden; }
.pc-name { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 700;
           font-size: 1.15rem; color: #3A59D1; }
.pc-headline { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 700;
               font-size: clamp(1.7rem, 3.4vw, 2.5rem); line-height: 1.14;
               letter-spacing: -0.015em; color: #16202B; max-width: 24em;
               margin: 0.5rem 0 0.9rem; }
.pc-sub { color: #46556A; font-size: 1.05rem; line-height: 1.6; max-width: 40rem; margin-bottom: 1.4rem; }
.pc-h2 { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 600;
         font-size: 1.35rem; color: #16202B; margin: 1.6rem 0 0.4rem; }
.pc-note { color: #46556A; line-height: 1.6; max-width: 42rem; margin-bottom: 0.8rem; }
.pc-foot { color: #6B7787; font-size: 0.9rem; margin-top: 3rem;
           border-top: 1px solid #DDE3EB; padding-top: 1rem; }
.pc-foot a { color: #3A59D1; }
</style>
""",
    unsafe_allow_html=True,
)


def load_runs():
    rows = []
    for p in sorted((ROOT / "results").glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict) or "accuracy" not in d:
            continue
        rows.append({
            "file": p.name,
            "prompt": Path(d["prompt"]).stem,
            "dataset": "holdout" if "holdout" in p.name else "golden",
            "runs_per_case": d.get("runs_per_case", 1),
            "accuracy": round(d["accuracy"] * 100, 1),
            "stability": None if d.get("stability") is None else round(d["stability"] * 100, 1),
            "p95_latency": d.get("p95_latency"),
            "input_tokens": d.get("total_in_tokens"),
        })
    return pd.DataFrame(rows)


def pick(main, prompt, dataset, col="accuracy"):
    r = main[(main["prompt"] == prompt) & (main["dataset"] == dataset)]
    return None if r.empty else float(r.iloc[-1][col])


df = load_runs()
main = df[df["runs_per_case"] == 3] if not df.empty else df

# ---------- Hero ----------
st.markdown('<div class="pc-name">PromptCI</div>', unsafe_allow_html=True)

v1g, v1h = pick(main, "v1", "golden"), pick(main, "v1", "holdout")
v2g, v2h = pick(main, "v2", "golden"), pick(main, "v2", "holdout")

if None not in (v1g, v1h, v2g, v2h):
    st.markdown(
        f'<div class="pc-headline">v2 scored {v2g:.1f}% on the tickets I tuned it on, '
        f'but {v2h:.1f}% on tickets it had never seen.</div>',
        unsafe_allow_html=True,
    )
    if v2h <= v1h + 1:
        tail = "The rules I added to v2 fixed the tickets I had looked at, and did not carry over to new ones."
    else:
        tail = "The rules I added to v2 helped on new tickets too."
    st.markdown(
        f'<div class="pc-sub">v1 scored {v1g:.1f}% and {v1h:.1f}% on the same two sets. {tail}</div>',
        unsafe_allow_html=True,
    )

    order = ["Golden set (tuned on)", "Holdout set (unseen)"]
    chart_df = pd.DataFrame([
        {"version": "v1", "set": order[0], "accuracy": v1g},
        {"version": "v1", "set": order[1], "accuracy": v1h},
        {"version": "v2", "set": order[0], "accuracy": v2g},
        {"version": "v2", "set": order[1], "accuracy": v2h},
    ])
    lo = int((min(v1g, v1h, v2g, v2h) - 10) // 5 * 5)

    base = alt.Chart(chart_df).encode(
        x=alt.X("set:N", sort=order, title=None, scale=alt.Scale(padding=0.6),
                axis=alt.Axis(labelFontSize=14, labelPadding=12, labelAngle=0,
                              domain=False, ticks=False)),
        y=alt.Y("accuracy:Q", title=None, scale=alt.Scale(domain=[lo, 100]),
                axis=alt.Axis(gridColor="#E3E8EF", domain=False, ticks=False,
                              labelFontSize=12, format=".0f")),
        color=alt.Color("version:N",
                        scale=alt.Scale(domain=["v1", "v2"], range=[V1_COLOR, V2_COLOR]),
                        legend=alt.Legend(orient="top", title=None, labelFontSize=13, symbolSize=200)),
    )
    lines = base.mark_line(strokeWidth=3)
    points = base.mark_point(filled=True, size=150, opacity=1)
    lab_v1 = (base.transform_filter(alt.datum.version == "v1")
              .mark_text(align="right", dx=-14, fontSize=14, fontWeight=600)
              .encode(text=alt.Text("accuracy:Q", format=".1f")))
    lab_v2 = (base.transform_filter(alt.datum.version == "v2")
              .mark_text(align="left", dx=14, fontSize=14, fontWeight=600)
              .encode(text=alt.Text("accuracy:Q", format=".1f")))
    chart = (alt.layer(lines, points, lab_v1, lab_v2)
             .properties(height=340)
             .configure_view(stroke=None)
             .configure(font="Instrument Sans"))
    st.altair_chart(chart, theme=None, width="stretch")
else:
    st.markdown('<div class="pc-headline">Prompt versions, tested like code.</div>', unsafe_allow_html=True)
    st.info("Results for v1 and v2 on both sets are needed to draw the comparison.")

# ---------- Tabs ----------
tab1, tab2 = st.tabs(["Runs", "Judge"])

with tab1:
    if df.empty:
        st.info("No result files found in the results folder.")
    else:
        t1, t2 = pick(main, "v1", "golden", "input_tokens"), pick(main, "v2", "golden", "input_tokens")
        if t1 and t2:
            st.markdown(
                f'<div class="pc-note">v2 sends about {t2 / t1:.1f}x more input tokens per request than v1, '
                f'because the prompt is longer. That is the price of the extra rules.</div>',
                unsafe_allow_html=True,
            )
        st.markdown('<div class="pc-h2">All runs</div>', unsafe_allow_html=True)
        show = df.rename(columns={
            "file": "Run", "prompt": "Prompt", "dataset": "Dataset",
            "runs_per_case": "Runs per case", "accuracy": "Accuracy (%)",
            "stability": "Stability (%)", "p95_latency": "p95 latency (s)",
            "input_tokens": "Input tokens"})
        st.dataframe(
            show, hide_index=True, width="stretch",
            column_config={"Accuracy (%)": st.column_config.ProgressColumn(
                "Accuracy (%)", min_value=0, max_value=100, format="%.1f")},
        )

        st.markdown('<div class="pc-h2">Tickets a run got wrong</div>', unsafe_allow_html=True)
        files = df["file"].tolist()
        default = next((i for i, f in enumerate(files) if f.startswith("v2_holdout")), len(files) - 1)
        choice = st.selectbox("Choose a run", files, index=default)
        run = json.loads((ROOT / "results" / choice).read_text(encoding="utf-8"))
        fails = [r for r in run["results"] if not r["ok"]]
        if not fails:
            st.success("This run got every ticket right.")
        else:
            st.dataframe(
                pd.DataFrame(fails)[["id", "input", "expected", "predicted"]].rename(
                    columns={"id": "Case", "input": "Ticket", "expected": "I labeled it",
                             "predicted": "Model said"}),
                hide_index=True, width="stretch")

with tab2:
    hp = ROOT / "data" / "human_labels.json"
    if not hp.exists():
        st.info("No human labels found in the data folder.")
    else:
        human = json.loads(hp.read_text(encoding="utf-8"))
        st.markdown(
            '<div class="pc-note">I labeled 52 ticket summaries pass or fail myself, then asked an LLM judge '
            'to do the same without seeing my labels. 12 of the summaries were made bad on purpose '
            '(wrong number, invented fact, missing detail).</div>',
            unsafe_allow_html=True,
        )
        names = {"j1": "j1: the LLM checks everything",
                 "j2": "j2: the LLM checks facts, code checks length"}
        rows = []
        for tag in ["j1", "j2"]:
            jp = ROOT / "results" / f"judge_{tag}.json"
            if not jp.exists():
                continue
            judge = json.loads(jp.read_text(encoding="utf-8"))
            keys = [k for k in human if k in judge]
            nat = [k for k in keys if not k.startswith("neg:")]
            neg = [k for k in keys if k.startswith("neg:")]

            def pct(ks):
                if not ks:
                    return None
                return round(100 * sum(human[k] == judge[k]["verdict"] for k in ks) / len(ks), 1)

            caught = sum(judge[k]["verdict"] == "fail" for k in neg)
            rows.append({"Judge": names[tag],
                         "Agreement with me, all (%)": pct(keys),
                         "Agreement with me, real summaries (%)": pct(nat),
                         "Bad-on-purpose summaries caught": f"{caught} of {len(neg)}"})
        if rows:
            st.dataframe(
                pd.DataFrame(rows), hide_index=True, width="stretch",
                column_config={
                    "Agreement with me, all (%)": st.column_config.ProgressColumn(
                        "Agreement with me, all (%)", min_value=0, max_value=100, format="%.1f"),
                    "Agreement with me, real summaries (%)": st.column_config.ProgressColumn(
                        "Agreement with me, real summaries (%)", min_value=0, max_value=100, format="%.1f"),
                })
        st.markdown(
            '<div class="pc-note">Both judges caught every summary that was bad on purpose. '
            'Neither caught the subtler problems I flagged in real summaries, so the judge works as a '
            'first screen, not as a replacement for reading the output.</div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="pc-foot">Code and method: '
    '<a href="https://github.com/aarati5/promptci">github.com/aarati5/promptci</a></div>',
    unsafe_allow_html=True,
)