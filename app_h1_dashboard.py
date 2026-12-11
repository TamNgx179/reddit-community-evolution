import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title="H1 Ablation Dashboard", layout="wide")

# Load data
@st.cache_data
def load_data():
    tables = Path("reports/tables/h1-ablation-20261109")
    ablation = pd.read_csv(tables / "ablation.csv")
    contrasts = pd.read_csv(tables / "contrasts.csv")
    per_class = pd.read_csv(tables / "per-class.csv")
    strata = pd.read_csv(tables / "main-strata.csv")
    return ablation, contrasts, per_class, strata

ablation, contrasts, per_class, strata = load_data()

# Sidebar - Inputs
st.sidebar.header("🔧 Experiment Controls")
window = st.sidebar.selectbox("Evaluation Window", ["main", "rolling"])
model_family = st.sidebar.multiselect(
    "Model Families",
    ablation["model"].unique(),
    default=ablation["model"].unique()
)
show_ci = st.sidebar.checkbox("Show Confidence Intervals", value=True)

# Title
st.title("🧪 H1 Ablation Dashboard: HeTCo Threshold Experiment")
st.markdown("""
**Hypothesis H1:** Threshold tuning on inner origins (Jul–Sep 2015) increases event recall at overlap lineages without increasing false events.  
**Result:** ❌ **H1 Refuted** — threshold 0.3 improves Macro-F1 (+0.013) but *decreases* tier-1 recall (0.651→0.508) and increases missed events.
""")

# KPI Row
col1, col2, col3, col4 = st.columns(4)
main_scores = ablation[ablation["window"] == "main"].set_index("model")
v4_f1 = main_scores.loc["HeTCo_v4", "macro_f1"]
v5_f1 = main_scores.loc["HeTCo_v5", "macro_f1"]
delta = v5_f1 - v4_f1

col1.metric("v4 Macro-F1 (baseline)", f"{v4_f1:.4f}")
col2.metric("v5 Macro-F1 (threshold 0.3)", f"{v5_f1:.4f}", f"{delta:+.4f}")
col3.metric("Tier-1 Recall (overlap)", "0.508", "-0.143", delta_color="inverse")
col4.metric("Paired CI includes 0?", "Yes", "Not significant")

st.divider()

# Chart 1: Macro-F1 Comparison
st.subheader("📊 Macro-F1 by Model Family")
window_data = ablation[ablation["window"] == window]
fig1 = px.bar(
    window_data,
    x="model", y="macro_f1",
    color="model",
    title=f"{window.capitalize()} Window - Fixed-six-class Macro-F1",
    labels={"macro_f1": "Macro-F1", "model": "Model"},
    text_auto=".4f"
)
fig1.update_layout(showlegend=False, yaxis_range=[0, 0.5])
st.plotly_chart(fig1, use_container_width=True)

# Chart 2: Tier-1 Error Breakdown
st.subheader("⚠️ Tier-1 Error Analysis (Main Window)")
main_errors = main_scores[["missed_events", "false_events", "wrong_event_type"]].T
main_errors.columns = ["v4 (argmax)", "v5 (threshold 0.3)"]
fig2 = go.Figure()
for col in main_errors.columns:
    fig2.add_trace(go.Bar(
        name=col,
        x=main_errors.index,
        y=main_errors[col],
        text=main_errors[col].round(1),
        textposition="auto"
    ))
fig2.update_layout(barmode="group", yaxis_title="Mean count per seed (571 samples)")
st.plotly_chart(fig2, use_container_width=True)

# Chart 3: Per-Class F1
st.subheader("📈 Per-Class F1 (Main Window)")
pc_main = per_class[per_class["window"] == "main"]
fig3 = px.bar(
    pc_main,
    x="event", y="f1",
    color="model",
    barmode="group",
    facet_col="model",
    title="Per-Class F1 by Model",
    labels={"f1": "F1", "event": "Event Class"}
)
st.plotly_chart(fig3, use_container_width=True)

# Chart 4: Strata Analysis - Focus on overlap target stratum
st.subheader("🎯 Strata Breakdown: Tier-1 Recall by History State (Main)")
strata_hetco = strata[strata["model"].isin(["HeTCo_v4", "HeTCo_v5"])]
fig4 = px.bar(
    strata_hetco,
    x="stratum", y="event_recall_tier1",
    color="model",
    barmode="group",
    title="Tier-1 Event Recall by Stratum (Overlap = missing_0.1_to_beta)",
    labels={"event_recall_tier1": "Tier-1 Recall", "stratum": "History State Stratum"}
)
st.plotly_chart(fig4, use_container_width=True)

# Chart 5: Threshold Sensitivity
st.subheader("🎚️ Threshold Sensitivity (Attention Family)")
attn_main = ablation[(ablation["window"] == "main") & (ablation["model"].str.contains("HeTCo"))]
fig5 = px.line(
    attn_main,
    x="model", y="macro_f1",
    markers=True,
    title="Macro-F1 across Decision Rules (v4=argmax, v5=threshold 0.3)",
    labels={"macro_f1": "Macro-F1", "model": "Decision Rule"}
)
st.plotly_chart(fig5, use_container_width=True)

# Data Tables
with st.expander("📋 Raw Data Tables"):
    tab1, tab2, tab3, tab4 = st.tabs(["Ablation Scores", "Contrasts", "Per-Class", "Strata"])
    tab1.dataframe(ablation)
    tab2.dataframe(contrasts)
    tab3.dataframe(per_class)
    tab4.dataframe(strata)

# Footer
st.divider()
st.caption("""
**Reproducibility:** All 90 fits (27 selection + 63 evaluation) pre-declared in frozen-protocol.json.  
**Data:** 2015 HeTCo pilot, 571 communities/seed, seeds 42/43/44. Separate from group full-study.  
**Code:** `notebooks/core/08_h1_ablation.ipynb` | `scripts/verify_h1_delivery.py`
""")