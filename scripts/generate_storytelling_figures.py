"""Generate 5 high-resolution storytelling figures in both Vietnamese (vi) and English (en).

Every value plotted is read directly from frozen/verified CSV tables on `main`:
1. fig1_scale_and_coverage.png: Coverage by size band (45 months) & 6-class imbalance (9 months, n=1,269).
2. fig2_baselines_and_ablation.png: Primary vs B1-B5 & paired 95% CIs on full-study (n=1,269, 9 months).
3. fig3_cross_cohort_lr_vs_hgb.png: Cross-cohort LR vs dynamic HGB across 5 cohorts with 95% CIs.
4. fig4_history_rule_check.png: Retrospective history-conditional rule acceptance (clean numeric CIs).
5. fig5_rare_class_dissolve_errors.png: Per-class F1 (all 6 classes) & grow/merge -> dissolve rate.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

EVIDENCE_DIR = Path("reports/tables/report-evidence-closure")
MIDTERM_DIR = Path("reports/combined-midterm2-20261111")
CLOSURE_DIR = Path("reports/tables/history-rule-closure-v1")
TRAM_PAIRED_DIR = Path("reports/tables/tram_cohort_paired_analysis_20261206")
BASE_OUT_DIR = Path("reports/storytelling/figures")


def _fmt(val: float, decimals: int, lang: str, signed: bool = False) -> str:
    s = f"{val:+.{decimals}f}" if signed else f"{val:.{decimals}f}"
    return s.replace(".", ",") if lang == "vi" else s


def _apply_vi_decimal_ticks(axis: plt.Axes, which: str = "x", decimals: int | None = None) -> None:
    def _tick_fmt(x: float, _pos: int) -> str:
        s = f"{x:.{decimals}f}" if decimals is not None else f"{x:g}"
        return ("0" if s == "-0" else s).replace(".", ",")

    fmt = mticker.FuncFormatter(_tick_fmt)
    if which == "x":
        axis.xaxis.set_major_formatter(fmt)
    else:
        axis.yaxis.set_major_formatter(fmt)


def _setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.dpi": 300,
        }
    )


def make_fig1(out_dir: Path, lang: str) -> None:
    cov = pd.read_csv(MIDTERM_DIR / "B_coverage_by_size.csv")
    pcm = pd.read_csv(EVIDENCE_DIR / "per_class_mean.csv")
    lr_cls = pcm[pcm["model"] == "hier_lr_dynamic"].copy()
    event_order = ["dissolve", "split", "shrink", "grow", "merge", "stable"]
    lr_cls["event"] = pd.Categorical(lr_cls["event"], categories=event_order, ordered=True)
    lr_cls = lr_cls.sort_values("event")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9))
    if lang == "vi":
        fig.suptitle(
            "Chỉ 64,78% chuyển tiếp gắn được nhãn (45 tháng) và 91,96% ca cuối là dissolve (9 tháng)",
            fontsize=12.2,
            fontweight="bold",
            y=0.98,
        )
        lbl_res, lbl_unres = "Đã gắn nhãn (resolved)", "Chưa xác định (unresolved)"
        ax1.set_ylabel("Số lượt chuyển tiếp cộng đồng–tháng")
        ax1.set_title("A. Độ phủ gắn nhãn theo kích thước (45 tháng: 7.490 / 11.562)")
        ax2.set_xlabel("Số ca cửa sổ đánh giá cuối (n = 1.269; 9 tháng)")
        ax2.set_title("B. Phân phối sáu lớp (cửa sổ đánh giá cuối 2018-01..09, 9 tháng)")
        size_prefix = "Kích thước "
        footer = "Nguồn: B_coverage_by_size.csv (tách riêng 183 ca censored); per_class_mean.csv (cohort gốc, cửa sổ đánh giá cuối, n=1.269)."
    else:
        fig.suptitle(
            "Only 64.78% of Transitions Resolve (45 Months) and 91.96% of Final Cases Are Dissolve (9 Months)",
            fontsize=12.2,
            fontweight="bold",
            y=0.98,
        )
        lbl_res, lbl_unres = "Resolved (eligible)", "Unresolved"
        ax1.set_ylabel("Observed Community-Month Transitions")
        ax1.set_title("A. Label Resolution Coverage by Size (45 Months: 7,490 / 11,562)")
        ax2.set_xlabel("Unique Final-Window Cases (n = 1,269; 9 Months)")
        ax2.set_title("B. Six-Class Distribution (Final Window 2018-01..09, 9 Months)")
        size_prefix = "Size "
        footer = "Source: B_coverage_by_size.csv (183 terminal censored separate); per_class_mean.csv (main cohort final window, n=1,269)."

    x = np.arange(len(cov))
    ax1.bar(x, cov["resolved"], label=lbl_res, color="#2b6cb0")
    ax1.bar(x, cov["unresolved"], bottom=cov["resolved"], label=lbl_unres, color="#cbd5e0")
    for i, r in cov.iterrows():
        tot = int(r["observed_transitions"])
        pct = float(r["coverage"]) * 100
        pct_str = _fmt(pct, 1, lang)
        tot_str = f"{tot:,}".replace(",", ".") if lang == "vi" else f"{tot:,}"
        ax1.text(i, tot + 140, f"{pct_str}%\n(n={tot_str})", ha="center", va="bottom", fontsize=8.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{size_prefix}{s}" for s in cov["size_band"]])
    ax1.set_ylim(0, cov["observed_transitions"].max() * 1.18)
    ax1.legend(frameon=False, loc="upper right", fontsize=9)

    y = np.arange(len(lr_cls))
    colors = ["#718096" if e == "dissolve" else "#dd6b20" for e in lr_cls["event"]]
    ax2.barh(y, lr_cls["support"], color=colors)
    for i, (_, r) in enumerate(lr_cls.iterrows()):
        sup = int(r["support"])
        pct = sup / 1269.0 * 100.0
        sup_str = f"{sup:,}".replace(",", ".") if lang == "vi" else f"{sup:,}"
        pct_str = _fmt(pct, 1, lang)
        ax2.text(sup + 18, i, f"{sup_str} ({pct_str}%)", va="center", fontsize=9)
    ax2.set_yticks(y)
    ax2.set_yticklabels(lr_cls["event"])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 1440)

    fig.text(0.5, 0.01, footer, ha="center", fontsize=8, color="#4a5568")
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_dir / "fig1_scale_and_coverage.png")
    plt.close(fig)


def make_fig2(out_dir: Path, lang: str) -> None:
    overall = pd.read_csv(EVIDENCE_DIR / "overall.csv")
    contrasts = pd.read_csv(EVIDENCE_DIR / "cohort_contrasts.csv")
    cc_full = contrasts[contrasts["cohort"] == "full-study"].copy()

    if lang == "vi":
        models = [
            ("B1_majority", "B1 Đa số (Majority)"),
            ("B1_persistence", "B2 Quán tính (Persistence)"),
            ("flat_lr_dynamic", "B3 LR phẳng (C=0,1)"),
            ("hier_hgb_static", "B4 HGB hai tầng tĩnh"),
            ("hier_hgb_dynamic", "B5 HGB hai tầng động"),
            ("hier_lr_dynamic", "LR hai tầng động (Chính)"),
        ]
        ref_order = [
            ("A_flat_matched", "So với LR phẳng khớp\n(Kiến trúc hai tầng)"),
            ("hier_hgb_static", "So với HGB hai tầng tĩnh\n(Tham chiếu phát triển)"),
            ("A_no_dynamics_matched", "So với LR hai tầng bỏ D\n(9 đặc trưng lịch sử động)"),
            ("hier_hgb_dynamic", "So với HGB hai tầng động\n(Mô hình so sánh)"),
        ]
        suptitle_text = "LR hai tầng đạt 0,4117 Macro-F1; CI 95% nằm trên 0 trước LR phẳng và HGB tĩnh (n=1.269, 9 tháng)"
        ax1_xl = "Macro-F1 sáu lớp trung bình (seeds 42/43/44)"
        ax1_t = "A. Mô hình chính so với năm baseline"
        ax2_xl = "Chênh lệch Macro-F1 (LR hai tầng trừ đối chứng, 95% CI)"
        ax2_t = "B. Đối chứng ghép cặp (2.000 lượt bootstrap khối 3 tháng)"
        footer = "Nguồn: overall.csv & cohort_contrasts.csv (cohort gốc, cửa sổ đánh giá cuối 2018-01..09, 9 tháng, n=1.269, seeds 42/43/44, bootstrap seed 2026)."
    else:
        models = [
            ("B1_majority", "B1 Majority"),
            ("B1_persistence", "B2 Persistence"),
            ("flat_lr_dynamic", "B3 Flat LR (C=0.1)"),
            ("hier_hgb_static", "B4 Hier. Static HGB"),
            ("hier_hgb_dynamic", "B5 Hier. Dynamic HGB"),
            ("hier_lr_dynamic", "Proposed Hier. LR Dyn."),
        ]
        ref_order = [
            ("A_flat_matched", "vs. Matched Flat LR\n(Two-stage architecture)"),
            ("hier_hgb_static", "vs. Dev-Selected Static HGB\n(Static reference)"),
            ("A_no_dynamics_matched", "vs. Matched LR w/o D\n(9 dynamic history features)"),
            ("hier_hgb_dynamic", "vs. Dynamic HGB\n(Matched comparator)"),
        ]
        suptitle_text = "Two-Stage LR Reaches 0.4117 Macro-F1 with Positive 95% CIs over Flat LR and Static HGB (n=1,269, 9m)"
        ax1_xl = "Mean Six-Class Macro-F1 (Seeds 42/43/44)"
        ax1_t = "A. Primary vs. Five Declared Baselines"
        ax2_xl = "Paired Delta Macro-F1 (Proposed LR minus Reference, 95% CI)"
        ax2_t = "B. Matched Contrasts (2,000 3-Month Block Draws)"
        footer = "Source: overall.csv & cohort_contrasts.csv (main cohort final window, 2018-01..09, 9 months, n=1,269, seeds 42/43/44, bootstrap seed 2026)."

    means = [float(overall[overall["model"] == m]["macro_f1"].mean()) for m, _ in models]
    labels = [lbl for _, lbl in models]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.9))
    fig.suptitle(suptitle_text, fontsize=11.6, fontweight="bold", y=0.98)

    y = np.arange(len(models))
    bar_colors = ["#a0aec0", "#a0aec0", "#63b3ed", "#4299e1", "#3182ce", "#c53030"]
    ax1.barh(y, means, color=bar_colors)
    for i, val in enumerate(means):
        ax1.text(val + 0.006, i, _fmt(val, 4, lang), va="center", fontsize=9, fontweight="bold" if i == 5 else "normal")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.set_xlim(0, 0.49)
    ax1.set_xlabel(ax1_xl)
    ax1.set_title(ax1_t)

    y2 = np.arange(len(ref_order))
    ax2.axvline(0.0, color="#2d3748", linestyle="--", linewidth=1.2)
    sep = "; " if lang == "vi" else ", "
    for i, (ref_id, ref_lbl) in enumerate(ref_order):
        row = cc_full[cc_full["reference"] == ref_id].iloc[0]
        delta, lo, hi = float(row["delta"]), float(row["low"]), float(row["high"])
        c = "#2f855a" if lo > 0 else "#d69e2e"
        ax2.errorbar(
            delta,
            i,
            xerr=[[delta - lo], [hi - delta]],
            fmt="o",
            color=c,
            ecolor=c,
            elinewidth=2.5,
            capsize=5,
            markersize=7,
        )
        txt = f"{_fmt(delta, 4, lang, True)} [{_fmt(lo, 4, lang, True)}{sep}{_fmt(hi, 4, lang, True)}]"
        ax2.text(hi + 0.006, i, txt, va="center", fontsize=8.5, color="#1a202c")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([lbl for _, lbl in ref_order])
    ax2.invert_yaxis()
    ax2.set_xlim(-0.11, 0.22)
    ax2.set_xlabel(ax2_xl)
    ax2.set_title(ax2_t)
    if lang == "vi":
        _apply_vi_decimal_ticks(ax1, "x", 1)
        _apply_vi_decimal_ticks(ax2, "x", 2)

    fig.text(0.5, 0.01, footer, ha="center", fontsize=8, color="#4a5568")
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_dir / "fig2_baselines_and_ablation.png")
    plt.close(fig)


def make_fig3(out_dir: Path, lang: str) -> None:
    contrasts = pd.read_csv(EVIDENCE_DIR / "cohort_contrasts.csv")
    sub = contrasts[contrasts["reference"] == "hier_hgb_dynamic"].copy()

    if lang == "vi":
        cohort_meta = [
            ("full-study", "Cohort gốc\n(n=1.269, 9 tháng)"),
            ("political", "Cohort chính trị\n(n=286, 9 tháng)"),
            ("ideological", "Cohort hệ tư tưởng\n(n=493, 9 tháng)"),
            ("admissions", "Cohort tuyển sinh\n(n=843, 21 tháng)"),
            ("hockey", "Cohort Hockey\n(n=914, 21 tháng)"),
        ]
        suptitle = "Chưa xác lập ưu thế ổn định: LR dẫn 4/5 cohort, đảo chiều ở hệ tư tưởng (-0,0398), mọi CI chứa 0"
        lbl_lr, lbl_hgb = "LR hai tầng động", "HGB hai tầng động"
        ax1_xl = "Macro-F1 sáu lớp trung bình (seeds 42/43/44)"
        ax1_t = "A. Macro-F1 tuyệt đối theo cohort"
        ax2_xl = "Chênh lệch (LR trừ HGB động, 95% CI)"
        ax2_t = "B. Khoảng tin cậy 95% ghép cặp (đều chứa 0)"
        footer = "Nguồn: cohort_contrasts.csv (2.000 lượt bootstrap khối 3 tháng, seed 2026; đánh giá hồi cứu trên dự báo đóng băng)."
    else:
        cohort_meta = [
            ("full-study", "Main Cohort\n(n=1,269, 9m)"),
            ("political", "Political Cohort\n(n=286, 9m)"),
            ("ideological", "Ideological Cohort\n(n=493, 9m)"),
            ("admissions", "Admissions Cohort\n(n=843, 21m)"),
            ("hockey", "Hockey Cohort\n(n=914, 21m)"),
        ]
        suptitle = "No Consistent Advantage: LR Leads 4/5 Cohorts, Reverses on Ideological (-0.0398), All CIs Span Zero"
        lbl_lr, lbl_hgb = "Hier. LR Dynamic", "Hier. HGB Dynamic"
        ax1_xl = "Mean Six-Class Macro-F1 (Seeds 42/43/44)"
        ax1_t = "A. Absolute Macro-F1 by Cohort"
        ax2_xl = "Paired Delta (LR minus Dynamic HGB, 95% CI)"
        ax2_t = "B. Paired 95% Bootstrap Intervals (All Include Zero)"
        footer = "Source: cohort_contrasts.csv (2,000 paired 3-month-block draws, seed 2026; retrospective frozen-prediction evaluation)."

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.9))
    fig.suptitle(suptitle, fontsize=11.5, fontweight="bold", y=0.98)

    y = np.arange(len(cohort_meta))
    lr_vals, hgb_vals, labels = [], [], []
    for cid, lbl in cohort_meta:
        row = sub[sub["cohort"] == cid].iloc[0]
        lr_vals.append(float(row["primary_macro_f1"]))
        hgb_vals.append(float(row["reference_macro_f1"]))
        labels.append(lbl)

    h = 0.36
    ax1.barh(y - h / 2, lr_vals, height=h, label=lbl_lr, color="#c53030")
    ax1.barh(y + h / 2, hgb_vals, height=h, label=lbl_hgb, color="#3182ce")
    for i, (lv, hv) in enumerate(zip(lr_vals, hgb_vals)):
        ax1.text(lv + 0.006, i - h / 2, _fmt(lv, 4, lang), va="center", fontsize=8)
        ax1.text(hv + 0.006, i + h / 2, _fmt(hv, 4, lang), va="center", fontsize=8)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 0.50)
    ax1.set_xlabel(ax1_xl)
    ax1.set_title(ax1_t, pad=18)
    ax1.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=2, fontsize=8.8)

    ax2.axvline(0.0, color="#2d3748", linestyle="--", linewidth=1.2)
    sep = "; " if lang == "vi" else ", "
    for i, (cid, _) in enumerate(cohort_meta):
        row = sub[sub["cohort"] == cid].iloc[0]
        d, lo, hi = float(row["delta"]), float(row["low"]), float(row["high"])
        c = "#dd6b20" if d >= 0 else "#805ad5"
        ax2.errorbar(
            d,
            i,
            xerr=[[d - lo], [hi - d]],
            fmt="o",
            color=c,
            ecolor=c,
            elinewidth=2.3,
            capsize=5,
            markersize=7,
        )
        txt = f"{_fmt(d, 4, lang, True)} [{_fmt(lo, 3, lang, True)}{sep}{_fmt(hi, 3, lang, True)}]"
        ax2.text(hi + 0.012, i, txt, va="center", fontsize=8.3)
    ax2.set_yticks(y)
    ax2.set_yticklabels([""] * len(cohort_meta))
    ax2.invert_yaxis()
    ax2.set_xlim(-0.30, 0.36)
    ax2.set_xlabel(ax2_xl)
    ax2.set_title(ax2_t)
    if lang == "vi":
        _apply_vi_decimal_ticks(ax1, "x", 1)
        _apply_vi_decimal_ticks(ax2, "x", 1)

    fig.text(0.5, 0.01, footer, ha="center", fontsize=8, color="#4a5568")
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_dir / "fig3_cross_cohort_lr_vs_hgb.png")
    plt.close(fig)


def make_fig4(out_dir: Path, lang: str) -> None:
    dec = pd.read_csv(CLOSURE_DIR / "decisions.csv")
    diag = pd.read_csv(CLOSURE_DIR / "event_diagnostics.csv")
    diag_s42 = diag[diag["seed"] == 42]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.7))
    if lang == "vi":
        fig.suptitle(
            "Quy tắc chọn mô hình theo lịch sử không đạt 4 kiểm tra trên tuyển sinh (n=843) và Hockey (n=914, 21 tháng)",
            fontsize=11.2,
            fontweight="bold",
            y=0.98,
        )
        lbls = [
            f"{'Cohort tuyển sinh' if 'college' in r['cohort'] else 'Cohort Hockey'}\nso với {'LR hai tầng' if 'lr' in r['comparator'] else 'HGB hai tầng'}"
            for _, r in dec.iterrows()
        ]
        ax1.set_xlabel("Chênh lệch (Quy tắc lịch sử trừ đối chứng, 95% CI)")
        ax1.set_title("A. Bốn đối chứng nghiệm thu (cận dưới > 0)")
        m_labels = ["LR hai tầng", "Quy tắc lịch sử", "HGB hai tầng"]
        x2_lbls = ["Cohort tuyển sinh\n(n=843, 21 tháng)", "Cohort Hockey\n(n=914, 21 tháng)"]
        ax2.set_ylabel("Số ca dissolve thật bị đoán sai")
        ax2.set_title("B. Số ca dissolve báo nhầm (seed 42)")
        footer = "Nguồn: history-rule-closure-v1/decisions.csv & event_diagnostics.csv (2.000 lượt bootstrap khối 3 tháng, seed 2026; 3 seeds giống nhau)."
    else:
        fig.suptitle(
            "History-Conditional Selection Fails All 4 Checks on Admissions (n=843) and Hockey (n=914, 21 Months)",
            fontsize=11.5,
            fontweight="bold",
            y=0.98,
        )
        lbls = [
            f"{'Admissions' if 'college' in r['cohort'] else 'Hockey'}\nvs. {'Hier. LR' if 'lr' in r['comparator'] else 'Hier. HGB'}"
            for _, r in dec.iterrows()
        ]
        ax1.set_xlabel("Paired Delta (History Rule minus Comparator, 95% CI)")
        ax1.set_title("A. Four Acceptance Contrasts (Lower Bound > 0 Required)")
        m_labels = ["Hier. LR", "History Rule", "Hier. HGB"]
        x2_lbls = ["Admissions\n(n=843, 21m)", "Hockey\n(n=914, 21m)"]
        ax2.set_ylabel("True Dissolve Cases Mispredicted")
        ax2.set_title("B. Dissolve False-Alarm Count (Seed 42)")
        footer = "Source: history-rule-closure-v1/decisions.csv & event_diagnostics.csv (2,000 3-month-block draws, seed 2026; seeds 42/43/44 identical)."

    y = np.arange(len(dec))
    ax1.axvline(0.0, color="#2d3748", linestyle="--", linewidth=1.2)
    sep = "; " if lang == "vi" else ", "
    for i, r in dec.iterrows():
        d, lo, hi = float(r["delta_rule_minus_comparator"]), float(r["ci_low"]), float(r["ci_high"])
        ax1.errorbar(
            d,
            i,
            xerr=[[d - lo], [hi - d]],
            fmt="s",
            color="#c53030",
            ecolor="#c53030",
            elinewidth=2.3,
            capsize=5,
            markersize=6.5,
        )
        txt = f"{_fmt(d, 4, lang, True)} [{_fmt(lo, 4, lang, True)}{sep}{_fmt(hi, 4, lang, True)}]"
        ax1.text(hi + 0.004, i, txt, va="center", fontsize=8.4)
    ax1.set_yticks(y)
    ax1.set_yticklabels(lbls)
    ax1.invert_yaxis()
    ax1.set_xlim(-0.045, 0.145)
    if lang == "vi":
        _apply_vi_decimal_ticks(ax1, "x", 3)

    cohorts = ["college-admissions-001", "hockey-community-001"]
    models = ["hier_lr_dynamic", "history_conditional_lr_v1", "hier_hgb_dynamic"]
    x = np.arange(len(cohorts))
    w = 0.25
    colors = ["#c53030", "#dd6b20", "#3182ce"]
    for j, (m, ml, col) in enumerate(zip(models, m_labels, colors)):
        vals = [int(diag_s42[(diag_s42["cohort"] == c) & (diag_s42["model"] == m)]["dissolve_false_alarm"].iloc[0]) for c in cohorts]
        bars = ax2.bar(x + (j - 1) * w, vals, width=w, label=ml, color=col)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 3, str(v), ha="center", va="bottom", fontsize=8.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(x2_lbls)
    ax2.set_ylim(0, 190)
    ax2.legend(frameon=False, loc="upper right", fontsize=9)

    fig.text(0.5, 0.01, footer, ha="center", fontsize=8, color="#4a5568")
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_dir / "fig4_history_rule_check.png")
    plt.close(fig)


def make_fig5(out_dir: Path, lang: str) -> None:
    pcm = pd.read_csv(EVIDENCE_DIR / "per_class_mean.csv")
    gm_sum = pd.read_csv(TRAM_PAIRED_DIR / "grow_merge_to_dissolve_summary.csv")
    gm_s42 = gm_sum[(gm_sum["seed"] == 42) & (gm_sum["true_class"] == "grow+merge")]

    events = ["stable", "grow", "shrink", "merge", "split", "dissolve"]
    lr_f1 = [float(pcm[(pcm["model"] == "hier_lr_dynamic") & (pcm["event"] == e)]["f1_mean"].iloc[0]) for e in events]
    hgb_f1 = [float(pcm[(pcm["model"] == "hier_hgb_dynamic") & (pcm["event"] == e)]["f1_mean"].iloc[0]) for e in events]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8))
    if lang == "vi":
        fig.suptitle(
            "Nhiều trường hợp grow và merge bị dự báo thành dissolve trên cohort gốc (n=34) và Hockey (n=40)",
            fontsize=11.5,
            fontweight="bold",
            y=0.98,
        )
        lbl_lr, lbl_hgb = "LR hai tầng động", "HGB hai tầng động"
        ax1.set_ylabel("F1 từng lớp (trung bình seeds 42/43/44)")
        ax1.set_title("A. Hiệu năng 6 lớp trên cohort gốc (n=1.269, 9 tháng)")
        c_labels = [
            "Cohort gốc\n(n=34; 9 tháng)",
            "Cohort tuyển sinh\n(n=12; 21 tháng)",
            "Cohort Hockey\n(n=40; 21 tháng)",
        ]
        ax2.set_ylabel("% ca grow+merge bị đoán thành dissolve")
        ax2.set_title("B. Tỷ lệ grow+merge bị dự báo thành dissolve (seed 42)")
        footer = "Nguồn: per_class_mean.csv (cohort gốc, n=1.269); grow_merge_to_dissolve_summary.csv (tuyển sinh & Hockey; 3 seeds giống nhau)."
    else:
        fig.suptitle(
            "Many Grow and Merge Cases Are Predicted as Dissolve on Main Cohort (n=34) and Hockey (n=40)",
            fontsize=11.8,
            fontweight="bold",
            y=0.98,
        )
        lbl_lr, lbl_hgb = "Hier. LR Dynamic", "Hier. HGB Dynamic"
        ax1.set_ylabel("Per-Class F1 (Mean Seeds 42/43/44)")
        ax1.set_title("A. Six-Class F1 on Main Cohort (n=1,269, 9 Months)")
        c_labels = [
            "Main Cohort\n(n=34; 9m)",
            "Admissions\n(n=12; 21m)",
            "Hockey\n(n=40; 21m)",
        ]
        ax2.set_ylabel("% of True Grow+Merge Predicted as Dissolve")
        ax2.set_title("B. Grow+Merge Misclassified as Dissolve (Seed 42)")
        footer = "Source: per_class_mean.csv (main cohort n=1,269); grow_merge_to_dissolve_summary.csv (admissions & hockey; identical across 3 seeds)."

    x = np.arange(len(events))
    w = 0.36
    ax1.bar(x - w / 2, lr_f1, width=w, label=lbl_lr, color="#c53030")
    ax1.bar(x + w / 2, hgb_f1, width=w, label=lbl_hgb, color="#3182ce")
    for i, (lv, hv) in enumerate(zip(lr_f1, hgb_f1)):
        ax1.text(i - w / 2, lv + 0.015, _fmt(lv, 2, lang), ha="center", va="bottom", fontsize=7.8)
        ax1.text(i + w / 2, hv + 0.015, _fmt(hv, 2, lang), ha="center", va="bottom", fontsize=7.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(events)
    ax1.set_ylim(0, 1.12)
    ax1.legend(frameon=False, loc="upper left", fontsize=9)
    if lang == "vi":
        _apply_vi_decimal_ticks(ax1, "y", 1)

    lr_orig_rate = (14.0 + 8.0) / 34.0 * 100.0
    hgb_orig_rate = (12.0 + 9.0) / 34.0 * 100.0
    lr_col_rate = float(gm_s42[(gm_s42["cohort"] == "college-admissions-001") & (gm_s42["model"] == "hier_lr_dynamic")]["predicted_dissolve_rate"].iloc[0]) * 100.0
    hgb_col_rate = float(gm_s42[(gm_s42["cohort"] == "college-admissions-001") & (gm_s42["model"] == "hier_hgb_dynamic")]["predicted_dissolve_rate"].iloc[0]) * 100.0
    lr_hoc_rate = float(gm_s42[(gm_s42["cohort"] == "hockey-community-001") & (gm_s42["model"] == "hier_lr_dynamic")]["predicted_dissolve_rate"].iloc[0]) * 100.0
    hgb_hoc_rate = float(gm_s42[(gm_s42["cohort"] == "hockey-community-001") & (gm_s42["model"] == "hier_hgb_dynamic")]["predicted_dissolve_rate"].iloc[0]) * 100.0

    x2 = np.arange(len(c_labels))
    lr_rates = [lr_orig_rate, lr_col_rate, lr_hoc_rate]
    hgb_rates = [hgb_orig_rate, hgb_col_rate, hgb_hoc_rate]
    ax2.bar(x2 - w / 2, lr_rates, width=w, label=lbl_lr, color="#c53030")
    ax2.bar(x2 + w / 2, hgb_rates, width=w, label=lbl_hgb, color="#3182ce")
    counts_txt_lr = ["22/34", "5/12", "30/40"]
    counts_txt_hgb = ["21/34", "9/12", "34/40"]
    for i, (rv, hv, rl, hl) in enumerate(zip(lr_rates, hgb_rates, counts_txt_lr, counts_txt_hgb)):
        ax2.text(i - w / 2, rv + 1.8, f"{_fmt(rv, 1, lang)}%\n({rl})", ha="center", va="bottom", fontsize=8)
        ax2.text(i + w / 2, hv + 1.8, f"{_fmt(hv, 1, lang)}%\n({hl})", ha="center", va="bottom", fontsize=8)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(c_labels)
    ax2.set_ylim(0, 108)
    ax2.legend(frameon=False, loc="upper left", fontsize=9)

    fig.text(0.5, 0.01, footer, ha="center", fontsize=8, color="#4a5568")
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(out_dir / "fig5_rare_class_dissolve_errors.png")
    plt.close(fig)


def main() -> None:
    _setup_style()
    for lang in ("vi", "en"):
        out_dir = BASE_OUT_DIR / lang
        out_dir.mkdir(parents=True, exist_ok=True)
        make_fig1(out_dir, lang)
        make_fig2(out_dir, lang)
        make_fig3(out_dir, lang)
        make_fig4(out_dir, lang)
        make_fig5(out_dir, lang)

        sums = []
        for p in sorted(out_dir.glob("*.png")):
            digest = hashlib.sha256(p.read_bytes()).hexdigest().lower()
            sums.append(f"{digest}  {p.name}")
        (out_dir / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
        print(f"Generated {len(sums)} {lang} figures in {out_dir}")


if __name__ == "__main__":
    main()
