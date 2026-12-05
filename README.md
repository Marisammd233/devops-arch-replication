# Replication Package: A Qualitative Study of Architectural Design Issues in DevOps

This repository provides a **Replicability (可复制)** replication package for **RQ2** (Content Analysis of Stack Overflow and DevOps Stack Exchange posts) from:

> Shahin, M., Rezaei Nasab, A., & Babar, M. A. (2021). *A Qualitative Study of Architectural Design Issues in DevOps*. arXiv:2108.06705v2.

## 1. Replication Scope

- **RQ1 (Qualitative Case Study)**: Not replicable because the original interview transcripts and 120+ pages of internal company documents are under NDA (`Research data are not shared`, p. 34).
- **RQ2 (Q&A Content Analysis)**: Replicated via the public **Stack Exchange API v2.3** (with equivalent SEDE SQL queries provided in `sql/`):
  1. **Exact verification** of all 19 representative posts explicitly cited in Section 4.2 (footnotes 17–35).
  2. **Historical snapshot replication** (`CreationDate <= 2021-06-30`) reproducing dataset size, overall popularity/difficulty metrics (Tables 4 & 5), and 11-group multi-label classification comparisons.
  3. **Three Extensions**:
     - **Extension A (Temporal Evolution)**: Comparing pre-2021 (`<= 2021-06-30`) vs. post-2021 (`> 2021-06-30`) volume, unanswered rate, and topic shifts.
     - **Extension B (Metric Robustness)**: Comparing arithmetic mean vs. median for `ViewCount` and `Span (hours)` to quantify extreme outlier distortion.
     - **Extension C (Tag Sensitivity)**: Comparing the paper's baseline tags (`devops` + `architecture`/`microservices`) against omitted cloud-native/CI-CD tags (`kubernetes`, `docker`, `continuous-integration`, `terraform`).

## 2. Repository Structure

```text
devops-arch-replication/
├── README.md
├── requirements.txt
├── sql/
│   ├── sede_stackoverflow.sql       # SEDE SQL query for Stack Overflow
│   └── sede_devops_se.sql           # SEDE SQL query for DevOps Stack Exchange
├── scripts/
│   ├── fetch_data.py                # Fetches live data via Stack Exchange API v2.3
│   └── analyze_and_plot.py          # Computes metrics, runs extensions, plots figures
├── data/
│   └── raw/
│       └── stackexchange_snapshot.json  # Raw fetched snapshot with UTC timestamp
└── outputs/
    ├── analysis_log.txt             # Reproducible CLI execution log
    ├── cited_posts_verification.csv # Verification table for 19 cited posts
    ├── replicated_table4_table5.csv # 11-group metric comparison table
    ├── tag_sensitivity.csv          # Extension C tag counts
    ├── replication_summary.md       # Formatted summary tables
    └── figures/
        ├── fig1_overall_comparison.png
        ├── fig2_group_distribution_popularity.png
        ├── fig3_time_evolution.png
        └── fig4_tag_sensitivity.png
```

## 3. Environment & Quick Start

Tested on **Windows + Python 3.12.6**.

```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python scripts/analyze_and_plot.py
```

## 4. Key Replication Findings

- **Historical Dataset Alignment (`<= 2021-06-30`)**: Retrieved **133** raw posts (Stack Overflow = **65**, DevOps SE = **68**), closely matching the paper's **132** raw posts (Stack Overflow = **65**, DevOps SE = **67**, deviation +0.8%).
- **19 Cited Posts Verification**: All 19/19 cited posts remain active. Notably, SO `#54535981` (Database) yields an exact accepted-answer span of **27.37 hours**, matching Table 5's `27.37` to two decimal places; DevOps SE `#711` (Availability & Scalability) has grown from 16,000 to **41,553 views**.
- **Overall Metrics (`<= 2021-06-30`)**:
  - `% No Accepted Answer`: **52.63%** vs. Paper **49.60%** (+3.03 pp, closely consistent).
  - `Avg. Score`: **3.35** vs. Paper **3.00** (+11.8%, consistent).
  - `Avg. Views`: **1854.65** vs. Paper **725.79** (natural 5-year accumulation), while **Median Views = 562.0** (Mean/Median = **3.30×**).
  - `Avg. Span (hours)`: **255.56** vs. Paper **195.75**, while **Median Span = 17.31 hours** (Mean/Median = **14.77×**), confirming severe right-skew distortion in the paper's arithmetic means.
- **Extension A (Longitudinal Decline)**: Post volume peaked in 2018 (38 posts) and dropped sharply after 2021 (only 48 posts across 2021-07 to 2026-12), while the unanswered rate rose from **52.63%** to **70.83%**.
- **Extension C (Tag Narrowing Bias)**: Up to 2021-06-30, omitted tags such as `docker + microservices` (**571** posts) and `kubernetes + microservices` (**363** posts) vastly outnumbered the paper's baseline `devops + architecture` (**25**) and `devops + microservices` (**30**).
