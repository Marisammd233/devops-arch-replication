#!/usr/bin/env python3
"""
Replication Analysis & Visualization for:
  Shahin, M., Rezaei Nasab, A., & Babar, M. A. (2021).
  "A Qualitative Study of Architectural Design Issues in DevOps" (arXiv:2108.06705v2)

Reads data/raw/stackexchange_snapshot.json and produces:
  - outputs/cited_posts_verification.csv
  - outputs/replicated_table4_table5.csv
  - outputs/replication_summary.md
  - outputs/figures/fig1_overall_comparison.png
  - outputs/figures/fig2_group_distribution_popularity.png
  - outputs/figures/fig3_time_evolution.png
  - outputs/figures/fig4_tag_sensitivity.png
"""

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

# Configure Chinese-compatible font on Windows with safe fallback
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "stackexchange_snapshot.json"
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Ground-truth values from Paper Table 4 & Table 5 (pp. 22-23)
PAPER_GROUPS = [
    # (group_name, posts, avg_views, avg_scores, pct_no_acc, span_h, pd_val)
    ("Configuration", 29, 835.00, 2.41, 58.62, 58.27, 0.15),
    ("The Complexity of (Micro) Services at the Design Level", 20, 496.20, 2.05, 50.00, 17.75, 0.36),
    ("Security", 11, 462.09, 3.18, 72.73, 10.66, 0.31),
    ("Container", 11, 368.45, 1.18, 36.36, 1259.49, 0.30),
    ("Availability and Scalability of Services", 8, 2280.37, 7.12, 25.00, 182.26, 0.07),
    ("Logging and Monitoring", 7, 256.57, 4.00, 42.86, 398.60, 0.56),
    ("Deployment", 6, 420.50, 2.00, 100.00, np.nan, 0.24),
    ("Setup and Architect DevOps Pipelines", 6, 1027.00, 2.00, 50.00, 1.02, 0.16),
    ("Test", 5, 1266.80, 4.00, 60.00, 1.48, 0.14),
    ("Database", 4, 332.00, 3.25, 25.00, 27.37, 0.53),
    ("Staging and Production", 4, 238.75, 1.75, 25.00, 0.62, 0.63),
]

PAPER_OVERALL = {
    "posts_per_group": 10.09,
    "avg_views": 725.79,
    "avg_scores": 3.00,
    "pct_no_acc": 49.60,
    "span_h": 195.75,
    "pd": 0.31,
}

# Transparent keyword-based multi-label taxonomy derived from Section 4.2.1 - 4.2.11
GROUP_RULES: Dict[str, List[str]] = {
    "Configuration": [
        r"\bconfig\w*", r"\bansible\b", r"\bchef\b", r"\bpuppet\b", r"\bterraform\b",
        r"\bhelm\b", r"\bplaybook\b", r"\byaml\b", r"\benv\s*var", r"\bsecret\w*", r"\bproperties\b",
    ],
    "The Complexity of (Micro) Services at the Design Level": [
        r"\bmicroservice\w*", r"\bmonolith\w*", r"\bdecoupl\w*", r"\bcoupl\w*",
        r"\bversioning\b", r"\bbackward\w*\s+compatib", r"\bbounded\s+context", r"\bapi\s+gateway",
        r"\bservice\s+mesh", r"\bshared\s+librar", r"\bdomain\s+driven",
    ],
    "Security": [
        r"\bsecurit\w*", r"\bauth\w*", r"\boauth\b", r"\bjwt\b", r"\bssl\b", r"\btls\b",
        r"\bcertificat\w*", r"\bpermission\w*", r"\bcredential\w*", r"\bvault\b", r"\bmaster\s+node",
        r"\bvulnerab\w*", r"\bdevsecops\b", r"\bfirewall\b",
    ],
    "Container": [
        r"\bdocker\w*", r"\bcontainer\w*", r"\bkubernetes\b", r"\bk8s\b", r"\bpod\b", r"\bpods\b",
        r"\bswarm\b", r"\bimage\w*\b", r"\becs\b", r"\beks\b", r"\bopenshift\b",
    ],
    "Availability and Scalability of Services": [
        r"\bavailab\w*", r"\bscalab\w*", r"\bscale\b", r"\bscaling\b", r"\bload\s*balanc\w*",
        r"\bhigh\s+availab", r"\breplicat\w*", r"\bcluster\w*", r"\bfailover\b", r"\bresilien\w*",
        r"\bauto[\s-]*scal", r"\bthroughput\b",
    ],
    "Logging and Monitoring": [
        r"\blog\b", r"\blogs\b", r"\blogging\b", r"\bmonitor\w*", r"\bobservab\w*",
        r"\bmetric\w*", r"\bprometheus\b", r"\bgrafana\b", r"\belk\b", r"\bkibana\b",
        r"\bconsul\b", r"\bganglia\b", r"\btracing\b", r"\balert\w*", r"\bhealth\s*check",
    ],
    "Deployment": [
        r"\bdeploy\w*", r"\brelease\w*", r"\brollout\b", r"\brollback\b", r"\bblue[\s-]*green",
        r"\bcanary\b", r"\bzero[\s-]*downtime", r"\bartifact\w*",
    ],
    "Setup and Architect DevOps Pipelines": [
        r"\bpipeline\w*", r"\bci/cd\b", r"\bcicd\b", r"\bjenkins\b", r"\bgitlab[\s-]*ci",
        r"\bazure[\s-]*pipeline", r"\bgithub[\s-]*action", r"\bbuild\s+system", r"\bmonorepo\b",
        r"\bbranching\b", r"\bgitflow\b", r"\bcontinuous\s+integration", r"\bcontinuous\s+delivery",
    ],
    "Test": [
        r"\btest\b", r"\btests\b", r"\btesting\b", r"\bqa\b", r"\bintegration\s+test",
        r"\bunit\s+test", r"\bend[\s-]*to[\s-]*end", r"\be2e\b", r"\bselenium\b", r"\bmock\w*",
    ],
    "Database": [
        r"\bdatabase\w*", r"\bdb\b", r"\bsql\b", r"\bmysql\b", r"\bpostgres\w*", r"\bmongodb\b",
        r"\brds\b", r"\bschema\b", r"\bmigration\b", r"\bstateful\b", r"\bredis\b",
    ],
    "Staging and Production": [
        r"\bstaging\b", r"\bproduction\s+env", r"\bdev/stage/prod\b", r"\btest\s+env",
        r"\bmultiple\s+env", r"\benvironments\b", r"\bpre[\s-]*prod", r"\bsandbox\b",
    ],
}

SHORT_NAMES = {
    "Configuration": "Configuration",
    "The Complexity of (Micro) Services at the Design Level": "Microservices\nComplexity",
    "Security": "Security",
    "Container": "Container",
    "Availability and Scalability of Services": "Availability &\nScalability",
    "Logging and Monitoring": "Logging &\nMonitoring",
    "Deployment": "Deployment",
    "Setup and Architect DevOps Pipelines": "DevOps\nPipelines",
    "Test": "Test",
    "Database": "Database",
    "Staging and Production": "Staging &\nProduction",
}


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def classify_post(title: str, body: str, tags: List[str]) -> List[str]:
    text = f"{title} {' '.join(tags)} {clean_html(body)}".lower()
    matched = []
    for grp, patterns in GROUP_RULES.items():
        hits = sum(1 for pat in patterns if re.search(pat, text))
        # Require at least 1 strong hit in title/tags OR >=2 hits in full text for precision
        title_tag_text = f"{title} {' '.join(tags)}".lower()
        tt_hits = sum(1 for pat in patterns if re.search(pat, title_tag_text))
        if tt_hits >= 1 or hits >= 2:
            matched.append(grp)
    if not matched:
        matched.append("The Complexity of (Micro) Services at the Design Level")
    return matched


def build_posts_df(raw: dict) -> pd.DataFrame:
    rows = []
    for site_key, site_label in [("devops_se", "DevOps SE"), ("stackoverflow", "Stack Overflow")]:
        ans_map = {int(k): v for k, v in raw[site_key]["answers"].items()}
        for q in raw[site_key]["questions"]:
            qid = q["question_id"]
            c_ts = q["creation_date"]
            acc_id = q.get("accepted_answer_id")
            span_h = np.nan
            if acc_id is not None and acc_id in ans_map:
                a_ts = ans_map[acc_id]["creation_date"]
                span_h = max(0.0, (a_ts - c_ts) / 3600.0)
            groups = classify_post(q.get("title", ""), q.get("body", ""), q.get("tags", []))
            rows.append(
                {
                    "site": site_label,
                    "question_id": qid,
                    "title": html.unescape(q.get("title", "")),
                    "tags": ";".join(q.get("tags", [])),
                    "creation_ts": c_ts,
                    "creation_date": datetime.fromtimestamp(c_ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                    "year": datetime.fromtimestamp(c_ts, tz=timezone.utc).year,
                    "view_count": int(q.get("view_count", 0)),
                    "score": int(q.get("score", 0)),
                    "answer_count": int(q.get("answer_count", 0)),
                    "has_accepted": acc_id is not None,
                    "accepted_answer_id": acc_id,
                    "span_hours": span_h,
                    "groups": groups,
                }
            )
    return pd.DataFrame(rows)


def compute_group_metrics(df: pd.DataFrame) -> pd.DataFrame:
    records = []
    for grp_name, p_posts, p_views, p_scores, p_no_acc, p_span, p_pd in PAPER_GROUPS:
        sub = df[df["groups"].apply(lambda gs: grp_name in gs)]
        n = len(sub)
        if n == 0:
            records.append(
                {
                    "Group": grp_name,
                    "Paper_Posts": p_posts, "Rep_Posts": 0,
                    "Paper_AvgViews": p_views, "Rep_AvgViews": np.nan, "Rep_MedViews": np.nan,
                    "Paper_AvgScore": p_scores, "Rep_AvgScore": np.nan,
                    "Paper_NoAccPct": p_no_acc, "Rep_NoAccPct": np.nan,
                    "Paper_SpanH": p_span, "Rep_AvgSpanH": np.nan, "Rep_MedSpanH": np.nan,
                    "Paper_PD": p_pd, "Rep_PD": np.nan,
                }
            )
            continue
        avg_views = sub["view_count"].mean()
        med_views = sub["view_count"].median()
        avg_score = sub["score"].mean()
        avg_ans = sub["answer_count"].mean()
        no_acc_pct = (1.0 - sub["has_accepted"].mean()) * 100.0
        valid_spans = sub["span_hours"].dropna()
        avg_span = valid_spans.mean() if len(valid_spans) > 0 else np.nan
        med_span = valid_spans.median() if len(valid_spans) > 0 else np.nan
        pd_val = (avg_ans / avg_views) * 100.0 if avg_views > 0 else np.nan

        records.append(
            {
                "Group": grp_name,
                "Paper_Posts": p_posts, "Rep_Posts": n,
                "Paper_AvgViews": p_views, "Rep_AvgViews": round(avg_views, 2), "Rep_MedViews": round(med_views, 2),
                "Paper_AvgScore": p_scores, "Rep_AvgScore": round(avg_score, 2),
                "Paper_NoAccPct": p_no_acc, "Rep_NoAccPct": round(no_acc_pct, 2),
                "Paper_SpanH": p_span,
                "Rep_AvgSpanH": round(avg_span, 2) if not np.isnan(avg_span) else np.nan,
                "Rep_MedSpanH": round(med_span, 2) if not np.isnan(med_span) else np.nan,
                "Paper_PD": p_pd, "Rep_PD": round(pd_val, 3),
            }
        )
    return pd.DataFrame(records)


def verify_cited_posts(raw: dict) -> pd.DataFrame:
    rows = []
    for site, block in raw["cited_posts"].items():
        q_map = {int(k): v for k, v in block["questions"].items()}
        a_map = {int(k): v for k, v in block["answers"].items()}
        for meta in block["meta"]:
            qid = meta["id"]
            q = q_map.get(qid)
            if not q:
                rows.append(
                    {
                        "Footnote": meta["footnote"], "Site": site, "PostID": qid,
                        "Paper_Group": meta["group"], "Status": "Deleted/Not Found",
                        "CreationDate": "", "Views": np.nan, "Score": np.nan,
                        "Answers": np.nan, "HasAccepted": False, "SpanHours": np.nan,
                        "Paper_Claims": meta["paper_claims"],
                    }
                )
                continue
            acc_id = q.get("accepted_answer_id")
            span_h = np.nan
            if acc_id is not None and acc_id in a_map:
                span_h = round(max(0.0, (a_map[acc_id]["creation_date"] - q["creation_date"]) / 3600.0), 2)
            rows.append(
                {
                    "Footnote": meta["footnote"],
                    "Site": "DevOps SE" if site == "devops" else "Stack Overflow",
                    "PostID": qid,
                    "Paper_Group": meta["group"],
                    "Status": "Active",
                    "CreationDate": datetime.fromtimestamp(q["creation_date"], tz=timezone.utc).strftime("%Y-%m-%d"),
                    "Views": int(q.get("view_count", 0)),
                    "Score": int(q.get("score", 0)),
                    "Answers": int(q.get("answer_count", 0)),
                    "HasAccepted": acc_id is not None,
                    "SpanHours": span_h,
                    "Paper_Claims": meta["paper_claims"],
                    "Title": html.unescape(q.get("title", "")),
                }
            )
    return pd.DataFrame(rows).sort_values("Footnote")


def plot_figures(df_hist: pd.DataFrame, df_post: pd.DataFrame, df_all: pd.DataFrame, grp_df: pd.DataFrame, sens_df: pd.DataFrame, fetch_date: str):
    # --- Figure 1: Overall Comparison & Mean vs Median Distortion (Extension B) ---
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)

    # Subplot A: Overall Metrics (Paper vs Replicated <=2021-06)
    rep_avg_views = df_hist["view_count"].mean()
    rep_med_views = df_hist["view_count"].median()
    rep_no_acc = (1.0 - df_hist["has_accepted"].mean()) * 100.0
    rep_avg_span = df_hist["span_hours"].dropna().mean()
    rep_med_span = df_hist["span_hours"].dropna().median()
    rep_pd = (df_hist["answer_count"].mean() / rep_avg_views) * 100.0 if rep_avg_views > 0 else 0

    metrics = ["No Accepted\nAnswer (%)", "Avg Score\n(x10)", "PD Ratio\n(x100)"]
    paper_vals = [PAPER_OVERALL["pct_no_acc"], PAPER_OVERALL["avg_scores"] * 10, PAPER_OVERALL["pd"] * 100]
    rep_vals = [rep_no_acc, df_hist["score"].mean() * 10, rep_pd * 100]
    x = np.arange(len(metrics))
    w = 0.35
    b1 = axes[0].bar(x - w/2, paper_vals, w, label="Paper Reported (2021)", color="#2B5B84")
    b2 = axes[0].bar(x + w/2, rep_vals, w, label=f"Replicated <=2021-06 (n={len(df_hist)})", color="#E07A5F")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(metrics, fontsize=10)
    axes[0].set_ylim(0, max(paper_vals + rep_vals) * 1.18)
    axes[0].set_title("(a) Overall Difficulty & Score Metrics: Paper vs. Replicated", fontsize=11, fontweight="bold")
    axes[0].legend(frameon=False, fontsize=9)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width()/2, h + 1.0, f"{h:.1f}", ha="center", va="bottom", fontsize=8.5)

    # Subplot B: Extension B - Mean vs Median Skewness
    skew_labels = ["ViewCount\n(Views)", "Accepted Span\n(Hours)"]
    mean_vals = [rep_avg_views, rep_avg_span]
    med_vals = [rep_med_views, rep_med_span]
    x2 = np.arange(len(skew_labels))
    b3 = axes[1].bar(x2 - w/2, mean_vals, w, label="Arithmetic Mean (Paper Metric)", color="#D9534F")
    b4 = axes[1].bar(x2 + w/2, med_vals, w, label="Median (Robust Metric)", color="#5CB85C")
    axes[1].set_yscale("log")
    axes[1].set_ylim(10, max(mean_vals) * 3.0)
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(skew_labels, fontsize=10)
    axes[1].set_ylabel("Value (Log Scale)", fontsize=10)
    axes[1].set_title("(b) Extension B: Extreme Skewness (Mean vs. Median)", fontsize=11, fontweight="bold")
    axes[1].legend(frameon=False, fontsize=9)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width()/2, h * 1.15, f"{h:.1f}", ha="center", va="bottom", fontsize=8.5)

    fig.suptitle(f"RQ2 Core Replication & Metric Skewness Analysis (Fetched: {fetch_date})", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "fig1_overall_comparison.png")
    plt.close(fig)

    # --- Figure 2: 11 Groups Popularity & Difficulty Comparison ---
    fig, axes = plt.subplots(2, 1, figsize=(12.5, 9.2), dpi=300)
    short_lbls = [SHORT_NAMES[g] for g in grp_df["Group"]]
    xg = np.arange(len(short_lbls))
    w = 0.28

    # Top: Popularity (Paper Avg Views vs Rep Avg Views vs Rep Median Views)
    axes[0].bar(xg - w, grp_df["Paper_AvgViews"], w, label="Paper Avg. Views (2021)", color="#2B5B84")
    axes[0].bar(xg, grp_df["Rep_AvgViews"], w, label="Replicated Avg. Views", color="#E07A5F")
    axes[0].bar(xg + w, grp_df["Rep_MedViews"], w, label="Replicated Median Views", color="#5CB85C")
    axes[0].set_xticks(xg)
    axes[0].set_xticklabels(short_lbls, fontsize=8.5)
    axes[0].set_ylabel("View Count", fontsize=10)
    axes[0].set_title("(a) Popularity by Architectural Design Issue Group: Paper Avg vs. Replicated Avg & Median", fontsize=11, fontweight="bold")
    axes[0].legend(frameon=False, fontsize=9)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    # Bottom: Difficulty (% No Accepted Answer: Paper vs Replicated)
    w2 = 0.36
    axes[1].bar(xg - w2/2, grp_df["Paper_NoAccPct"], w2, label="Paper % No Accepted Answer", color="#3D405B")
    axes[1].bar(xg + w2/2, grp_df["Rep_NoAccPct"], w2, label="Replicated % No Accepted Answer", color="#F2CC8F")
    axes[1].set_xticks(xg)
    axes[1].set_xticklabels(short_lbls, fontsize=8.5)
    axes[1].set_ylabel("% Questions Without Accepted Answer", fontsize=10)
    axes[1].set_ylim(0, 115)
    axes[1].set_title("(b) Difficulty by Architectural Design Issue Group: Paper vs. Replicated", fontsize=11, fontweight="bold")
    axes[1].legend(frameon=False, fontsize=9)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for i, (pv, rv) in enumerate(zip(grp_df["Paper_NoAccPct"], grp_df["Rep_NoAccPct"])):
        axes[1].text(i - w2/2, pv + 1.5, f"{pv:.0f}%", ha="center", va="bottom", fontsize=7.5)
        if not np.isnan(rv):
            axes[1].text(i + w2/2, rv + 1.5, f"{rv:.0f}%", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig2_group_distribution_popularity.png")
    plt.close(fig)

    # --- Figure 3: Extension A - Temporal Evolution (<=2021-06 vs >2021-06) ---
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=300)

    yr_counts = df_all.groupby(["year", "site"]).size().unstack(fill_value=0)
    yr_counts.plot(kind="bar", stacked=True, ax=axes[0], color=["#2B5B84", "#E07A5F"])
    axes[0].set_title("(a) Annual Post Volume (2012-2026) by Platform", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("Number of Posts")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    axes[0].legend(title="Platform", frameon=False)

    # Period share comparison across 11 groups
    hist_shares, post_shares = [], []
    for g in grp_df["Group"]:
        hs = (df_hist["groups"].apply(lambda gs: g in gs).sum() / max(len(df_hist), 1)) * 100
        ps = (df_post["groups"].apply(lambda gs: g in gs).sum() / max(len(df_post), 1)) * 100
        hist_shares.append(hs)
        post_shares.append(ps)
    y_pos = np.arange(len(short_lbls))
    h_bar = 0.38
    axes[1].barh(y_pos - h_bar/2, hist_shares, h_bar, label=f"<=2021-06 (n={len(df_hist)})", color="#2B5B84")
    axes[1].barh(y_pos + h_bar/2, post_shares, h_bar, label=f">2021-06 (n={len(df_post)})", color="#81B29A")
    axes[1].set_yticks(y_pos)
    axes[1].set_yticklabels([s.replace("\n", " ") for s in short_lbls], fontsize=8.5)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Percentage of Posts Mentioning Issue (%)")
    axes[1].set_title("(b) Topic Shift: Pre-2021 vs. Post-2021", fontsize=11, fontweight="bold")
    axes[1].legend(frameon=False, fontsize=9)
    axes[1].grid(axis="x", linestyle="--", alpha=0.4)

    fig.suptitle(f"Extension A: Longitudinal Evolution of DevOps Architectural Issues (Fetched: {fetch_date})", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "fig3_time_evolution.png")
    plt.close(fig)

    # --- Figure 4: Extension C - Tag Selection Sensitivity ---
    fig, ax = plt.subplots(figsize=(11.5, 6.0), dpi=300)
    s_sorted = sens_df.sort_values("count_up_to_2021_06_30", ascending=True)
    colors = ["#2B5B84" if "Paper baseline" in lbl else "#E07A5F" for lbl in s_sorted["label"]]
    y_s = np.arange(len(s_sorted))
    bars = ax.barh(y_s, s_sorted["count_up_to_2021_06_30"], color=colors, height=0.65)
    ax.set_yticks(y_s)
    ax.set_yticklabels(s_sorted["label"], fontsize=9.5)
    ax.set_xlabel("Stack Overflow Question Count (Created <= 2021-06-30, Log Scale)", fontsize=10)
    ax.set_xscale("log")
    ax.set_xlim(0.7, s_sorted["count_up_to_2021_06_30"].max() * 1.8)
    ax.set_title("Extension C: Tag Narrowing Bias on Stack Overflow (Baseline vs. Omitted Tags)", fontsize=11, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    for bar in bars:
        w_val = bar.get_width()
        ax.text(w_val * 1.12, bar.get_y() + bar.get_height()/2, f"{int(w_val):,}", va="center", ha="left", fontsize=9)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig4_tag_sensitivity.png")
    plt.close(fig)


def main():
    with open(RAW_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)

    meta = raw["metadata"]
    cutoff_ts = meta["cutoff_ts"]
    fetch_date = meta["fetched_at_utc"][:10]

    print(f"=== Running Replication Analysis (Dataset fetched at {meta['fetched_at_utc']}) ===")

    # 1. Verify 19 cited posts
    cited_df = verify_cited_posts(raw)
    cited_df.to_csv(OUT_DIR / "cited_posts_verification.csv", index=False, encoding="utf-8-sig")
    print(f"\n[1] Verified {len(cited_df)} explicitly cited posts (Active: {(cited_df['Status']=='Active').sum()}/{len(cited_df)}).")

    # 2. Build full dataset and split by cutoff
    df_all = build_posts_df(raw)
    df_hist = df_all[df_all["creation_ts"] <= cutoff_ts].copy()
    df_post = df_all[df_all["creation_ts"] > cutoff_ts].copy()

    so_hist = len(df_hist[df_hist["site"] == "Stack Overflow"])
    do_hist = len(df_hist[df_hist["site"] == "DevOps SE"])
    print(f"\n[2] Dataset Sizes:")
    print(f"    Historical (<=2021-06-30): Total={len(df_hist)} (Stack Overflow={so_hist}, DevOps SE={do_hist}) | Paper raw=132 (SO=65, DevOps SE=67)")
    print(f"    Post-Paper (> 2021-06-30): Total={len(df_post)} (Stack Overflow={len(df_post[df_post['site']=='Stack Overflow'])}, DevOps SE={len(df_post[df_post['site']=='DevOps SE'])})")

    # 3. Compute 11-group metrics for historical window
    grp_df = compute_group_metrics(df_hist)
    grp_df.to_csv(OUT_DIR / "replicated_table4_table5.csv", index=False, encoding="utf-8-sig")

    # Spearman rank correlations between paper and replicated 11-group rankings
    valid_pop = grp_df.dropna(subset=["Paper_AvgViews", "Rep_AvgViews"])
    rho_views, p_views = spearmanr(valid_pop["Paper_AvgViews"], valid_pop["Rep_AvgViews"])
    valid_diff = grp_df.dropna(subset=["Paper_NoAccPct", "Rep_NoAccPct"])
    rho_diff, p_diff = spearmanr(valid_diff["Paper_NoAccPct"], valid_diff["Rep_NoAccPct"])
    rho_posts, p_posts = spearmanr(grp_df["Paper_Posts"], grp_df["Rep_Posts"])

    print(f"\n[3] Rank Correlations (Paper vs Replicated 11 Groups):")
    print(f"    Post Volume Spearman rho       = {rho_posts:.3f} (p={p_posts:.4f})")
    print(f"    Avg. Views Spearman rho        = {rho_views:.3f} (p={p_views:.4f})")
    print(f"    % No Accepted Ans Spearman rho = {rho_diff:.3f} (p={p_diff:.4f})")

    # Overall metrics
    ov_avg_views = df_hist["view_count"].mean()
    ov_med_views = df_hist["view_count"].median()
    ov_avg_score = df_hist["score"].mean()
    ov_no_acc = (1.0 - df_hist["has_accepted"].mean()) * 100.0
    ov_avg_span = df_hist["span_hours"].dropna().mean()
    ov_med_span = df_hist["span_hours"].dropna().median()
    ov_pd = (df_hist["answer_count"].mean() / ov_avg_views) * 100.0

    print(f"\n[4] Overall Historical Metrics (Paper vs Replicated <=2021-06):")
    print(f"    Avg. Views      : Paper={PAPER_OVERALL['avg_views']:.2f} | Rep Mean={ov_avg_views:.2f} | Rep Median={ov_med_views:.1f} (Mean/Med={ov_avg_views/ov_med_views:.2f}x)")
    print(f"    Avg. Score      : Paper={PAPER_OVERALL['avg_scores']:.2f} | Rep Mean={ov_avg_score:.2f} | Rep Median={df_hist['score'].median():.1f}")
    print(f"    % No Accepted   : Paper={PAPER_OVERALL['pct_no_acc']:.2f}% | Rep={ov_no_acc:.2f}% (Abs Diff={ov_no_acc - PAPER_OVERALL['pct_no_acc']:+.2f}%)")
    print(f"    Avg. Span (hrs) : Paper={PAPER_OVERALL['span_h']:.2f} | Rep Mean={ov_avg_span:.2f} | Rep Median={ov_med_span:.2f} (Mean/Med={ov_avg_span/ov_med_span:.2f}x)")
    print(f"    PD Ratio        : Paper={PAPER_OVERALL['pd']:.2f} | Rep={ov_pd:.3f}")

    # 4. Tag sensitivity
    sens_df = pd.DataFrame(raw["tag_sensitivity"])
    sens_df.to_csv(OUT_DIR / "tag_sensitivity.csv", index=False, encoding="utf-8-sig")

    # 5. Generate figures
    plot_figures(df_hist, df_post, df_all, grp_df, sens_df, fetch_date)
    print(f"\n[5] Saved 4 figures to {FIG_DIR}")

    # 6. Write comprehensive markdown report
    md_lines = [
        "# RQ2 复现实验结果汇总报告",
        "",
        f"- **数据抓取时间（UTC）**：`{meta['fetched_at_utc']}`",
        f"- **API 总调用次数**：`{meta['total_api_calls']}`",
        f"- **历史复现截止日期**：`2021-06-30`（对齐原论文 2021 年 6 月数据窗口）",
        f"- **DevOps SE 发现的匹配标签**：`{', '.join(meta['devops_discovered_tags'])}`",
        "",
        "## 一、核心复现结果对比（对应报告 4.6 节）",
        "",
        "| 实验 / 指标 | 原文报告值（Table 4 / Table 5） | 复现值（<=2021-06 快照） | 绝对偏差 / 相对偏差 | 复现中位数（扩展验证 B） |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| 原始检索帖子数（SO + DevOps SE） | 132（SO 65 + DevOps SE 67） | {len(df_hist)}（SO {so_hist} + DevOps SE {do_hist}） | {len(df_hist)-132:+d}（{(len(df_hist)-132)/132*100:+.1f}%） | — |",
        f"| 整体平均浏览量（Avg. Views） | 725.79 | {ov_avg_views:.2f} | {ov_avg_views-725.79:+.2f}（{(ov_avg_views-725.79)/725.79*100:+.1f}%） | **{ov_med_views:.1f}**（均值/中位数={ov_avg_views/ov_med_views:.2f}x） |",
        f"| 整体平均得分（Avg. Scores） | 3.00 | {ov_avg_score:.2f} | {ov_avg_score-3.00:+.2f}（{(ov_avg_score-3.00)/3.00*100:+.1f}%） | {df_hist['score'].median():.1f} |",
        f"| 无采纳答案比例（% No Accepted） | 49.60% | {ov_no_acc:.2f}% | {ov_no_acc-49.60:+.2f} pp | — |",
        f"| 平均采纳耗时（Span, hours） | 195.75 | {ov_avg_span:.2f} | {ov_avg_span-195.75:+.2f}（{(ov_avg_span-195.75)/195.75*100:+.1f}%） | **{ov_med_span:.2f}**（均值/中位数={ov_avg_span/ov_med_span:.2f}x） |",
        f"| 相对难度比率（PD） | 0.31 | {ov_pd:.3f} | {ov_pd-0.31:+.3f} | — |",
        "",
        "### 11 组分类排名相关性（Spearman 秩相关）",
        f"- **各组帖子数分布**：$\\rho = {rho_posts:.3f}$ ($p = {p_posts:.4f}$)",
        f"- **各组流行度（Avg. Views）**：$\\rho = {rho_views:.3f}$ ($p = {p_views:.4f}$)",
        f"- **各组难度（% No Accepted Answer）**：$\\rho = {rho_diff:.3f}$ ($p = {p_diff:.4f}$)",
        "",
        "## 二、11 组详细对比表",
        "",
        grp_df.to_markdown(index=False),
        "",
        "## 三、19 篇原文引用帖子逐篇核验（Footnote 17–35）",
        "",
        cited_df[["Footnote", "Site", "PostID", "Paper_Group", "CreationDate", "Views", "Score", "Answers", "HasAccepted", "SpanHours", "Paper_Claims"]].to_markdown(index=False),
        "",
        "## 四、扩展验证结果（对应报告 4.8 节）",
        "",
        f"- **扩展验证 A（时间演化）**：2021-06-30 之后新增帖子 **{len(df_post)}** 篇（SO {len(df_post[df_post['site']=='Stack Overflow'])} 篇，DevOps SE {len(df_post[df_post['site']=='DevOps SE'])} 篇），无采纳答案比例从历史期的 **{ov_no_acc:.2f}%** 变化为新时期的 **{(1.0 - df_post['has_accepted'].mean())*100:.2f}%**。",
        f"- **扩展验证 B（均值 vs 中位数稳健性）**：在历史复现集中，浏览量均值（{ov_avg_views:.1f}）是中位数（{ov_med_views:.1f}）的 **{ov_avg_views/ov_med_views:.2f} 倍**；采纳耗时均值（{ov_avg_span:.1f} 小时）是中位数（{ov_med_span:.2f} 小时）的 **{ov_avg_span/ov_med_span:.2f} 倍**，定量证实了原论文仅用算术均值排序存在严重极值扭曲。",
        "- **扩展验证 C（标签窄化敏感性）**：详见下表与 `fig4_tag_sensitivity.png`：",
        "",
        sens_df.to_markdown(index=False),
    ]

    with open(OUT_DIR / "replication_summary.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"[6] Saved comprehensive markdown report to {OUT_DIR / 'replication_summary.md'}")


if __name__ == "__main__":
    main()
