#!/usr/bin/env python3
"""
Replication Data Fetcher for:
  Shahin, M., Rezaei Nasab, A., & Babar, M. A. (2021).
  "A Qualitative Study of Architectural Design Issues in DevOps" (arXiv:2108.06705v2)

Uses the public Stack Exchange API v2.3 to fetch:
  1. All 19 representative posts explicitly cited in Section 4.2 (footnotes 17-35).
  2. DevOps Stack Exchange posts matching *architect* or *microservice* tags (full history).
  3. Stack Overflow posts matching *devops* AND (*architect* OR *microservice*) tags (full history).
  4. Creation timestamps of all accepted answers (to compute exact Span in hours).
  5. Extension C (Tag Sensitivity): total post counts for broader DevOps/cloud-native architecture tags.
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Set

import requests

BASE_URL = "https://api.stackexchange.com/2.3"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Paper cutoff date: latest accessed date in references [28, 32] is 11/06/2021; v2 submitted 13 Nov 2021
CUTOFF_TS = int(datetime(2021, 6, 30, 23, 59, 59, tzinfo=timezone.utc).timestamp())

# Explicitly cited posts in Section 4.2 (footnotes 17-35)
CITED_POSTS = {
    "devops": [
        {"id": 3498, "group": "Configuration", "footnote": 17, "paper_claims": "8000 views"},
        {"id": 105,  "group": "Configuration", "footnote": 18, "paper_claims": "Ansible + runit jar config"},
        {"id": 2320, "group": "The Complexity of (Micro) Services at the Design Level", "footnote": 20, "paper_claims": "Most favorite in group"},
        {"id": 2105, "group": "Security", "footnote": 22, "paper_claims": "Jenkins Master vs Slave security"},
        {"id": 2157, "group": "Container", "footnote": 25, "paper_claims": "Highest scored on DevOps SE"},
        {"id": 711,  "group": "Availability and Scalability of Services", "footnote": 26, "paper_claims": "16000 views, 17 favorites, 40 score"},
        {"id": 2779, "group": "Availability and Scalability of Services", "footnote": 27, "paper_claims": "Azure Service Fabric availability"},
        {"id": 1195, "group": "Logging and Monitoring", "footnote": 29, "paper_claims": "Monitoring microservice inside Docker"},
        {"id": 8952, "group": "Deployment", "footnote": 30, "paper_claims": "Tracking deployed microservice instances"},
        {"id": 2542, "group": "Setup and Architect DevOps Pipelines", "footnote": 31, "paper_claims": "5000 views, 5 favorites, 7 scores (also cited in Test)"},
        {"id": 731,  "group": "Test", "footnote": 32, "paper_claims": "Highest scored in Test group"},
        {"id": 4058, "group": "Database", "footnote": 34, "paper_claims": "Read-only DB inside Docker containers"},
    ],
    "stackoverflow": [
        {"id": 38440876, "group": "The Complexity of (Micro) Services at the Design Level", "footnote": 19, "paper_claims": "Highest viewed in group"},
        {"id": 56696750, "group": "The Complexity of (Micro) Services at the Design Level", "footnote": 21, "paper_claims": "Synchronizing microservices versions"},
        {"id": 55281504, "group": "Security", "footnote": 23, "paper_claims": "2000 views"},
        {"id": 34938674, "group": "Container", "footnote": 24, "paper_claims": "Highest viewed in group"},
        {"id": 48134800, "group": "Availability and Scalability of Services", "footnote": 28, "paper_claims": "Scalability & HA with/without Docker"},
        {"id": 54535981, "group": "Database", "footnote": 33, "paper_claims": "Highest viewed on SO in Database"},
        {"id": 54837671, "group": "Staging and Production", "footnote": 35, "paper_claims": "Highest views/favorites/scores in group"},
    ],
}

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "DevOps-Arch-Replication-Study/1.0"})
API_CALLS = 0


def se_get(endpoint: str, params: dict) -> dict:
    global API_CALLS
    url = f"{BASE_URL}/{endpoint}"
    for attempt in range(3):
        resp = SESSION.get(url, params=params, timeout=30)
        API_CALLS += 1
        data = resp.json()
        if "backoff" in data:
            wait_s = int(data["backoff"]) + 1
            print(f"  [Backoff] Sleeping {wait_s}s as requested by API...")
            time.sleep(wait_s)
        if resp.status_code == 200 and "error_id" not in data:
            time.sleep(0.35)
            return data
        print(f"  [Warn] Attempt {attempt+1} failed: status={resp.status_code}, data={data}")
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Failed API call to {url} with params={params}")


def discover_tags(site: str, substrings: List[str], min_count: int = 1) -> List[str]:
    found: Set[str] = set()
    for sub in substrings:
        data = se_get("tags", {"site": site, "inname": sub, "pagesize": 100, "sort": "popular", "order": "desc"})
        for item in data.get("items", []):
            if item.get("count", 0) >= min_count:
                found.add(item["name"])
    return sorted(found)


def fetch_questions_by_tag(site: str, tagged: str, max_pages: int = 5) -> List[dict]:
    items: List[dict] = []
    for page in range(1, max_pages + 1):
        data = se_get(
            "questions",
            {
                "site": site,
                "tagged": tagged,
                "pagesize": 100,
                "page": page,
                "sort": "creation",
                "order": "asc",
                "filter": "withbody",
            },
        )
        batch = data.get("items", [])
        items.extend(batch)
        if not data.get("has_more", False):
            break
    return items


def fetch_questions_by_ids(site: str, qids: List[int]) -> List[dict]:
    if not qids:
        return []
    id_str = ";".join(str(x) for x in qids)
    data = se_get(f"questions/{id_str}", {"site": site, "pagesize": 100, "filter": "withbody"})
    return data.get("items", [])


def fetch_answers_by_ids(site: str, aids: List[int]) -> Dict[int, dict]:
    result: Dict[int, dict] = {}
    unique_ids = sorted(set(aids))
    for i in range(0, len(unique_ids), 100):
        chunk = unique_ids[i : i + 100]
        id_str = ";".join(str(x) for x in chunk)
        data = se_get(f"answers/{id_str}", {"site": site, "pagesize": 100})
        for ans in data.get("items", []):
            result[ans["answer_id"]] = ans
    return result


def fetch_total_count(site: str, tagged: str, todate: int = None) -> int:
    params = {"site": site, "tagged": tagged, "filter": "total"}
    if todate is not None:
        params["todate"] = todate
    data = se_get("questions", params)
    return int(data.get("total", 0))


def main():
    start_iso = datetime.now(timezone.utc).isoformat()
    print(f"=== Starting Stack Exchange API Replication Fetch at {start_iso} ===")

    # 1. Fetch 19 explicitly cited posts
    print("\n[Step 1] Fetching 19 explicitly cited posts from Section 4.2...")
    cited_fetched = {}
    for site, entries in CITED_POSTS.items():
        qids = [e["id"] for e in entries]
        qs = fetch_questions_by_ids(site, qids)
        q_map = {q["question_id"]: q for q in qs}
        aids = [q["accepted_answer_id"] for q in qs if "accepted_answer_id" in q]
        a_map = fetch_answers_by_ids(site, aids) if aids else {}
        cited_fetched[site] = {"questions": q_map, "answers": a_map, "meta": entries}
        print(f"  Site={site}: requested {len(qids)}, fetched {len(qs)}, accepted_answers={len(a_map)}")

    # 2. Fetch DevOps Stack Exchange posts with *architect* or *microservice* tags
    print("\n[Step 2] Discovering tags and fetching DevOps Stack Exchange posts...")
    devops_tags = discover_tags("devops", ["architect", "microservice"], min_count=1)
    print(f"  Discovered DevOps SE tags: {devops_tags}")
    devops_posts: Dict[int, dict] = {}
    for tag in devops_tags:
        qs = fetch_questions_by_tag("devops", tag, max_pages=5)
        for q in qs:
            devops_posts[q["question_id"]] = q
        print(f"    tag='{tag}': fetched {len(qs)} posts (unique total={len(devops_posts)})")

    devops_aids = [q["accepted_answer_id"] for q in devops_posts.values() if "accepted_answer_id" in q]
    devops_answers = fetch_answers_by_ids("devops", devops_aids)
    print(f"  Fetched {len(devops_answers)} accepted answers for DevOps SE.")

    # 3. Fetch Stack Overflow posts with *devops* AND (*architect* OR *microservice*) tags
    print("\n[Step 3] Fetching Stack Overflow posts matching *devops* AND (*architect* OR *microservice*)...")
    so_tag_pairs = [
        "devops;architecture",
        "devops;microservices",
        "devops;software-architecture",
        "devops;microservice-architecture",
        "azure-devops;architecture",
        "azure-devops;microservices",
        "azure-devops;software-architecture",
        "aws-devops;architecture",
        "aws-devops;microservices",
    ]
    so_posts: Dict[int, dict] = {}
    for pair in so_tag_pairs:
        qs = fetch_questions_by_tag("stackoverflow", pair, max_pages=5)
        for q in qs:
            so_posts[q["question_id"]] = q
        print(f"    tagged='{pair}': fetched {len(qs)} posts (unique total={len(so_posts)})")

    so_aids = [q["accepted_answer_id"] for q in so_posts.values() if "accepted_answer_id" in q]
    so_answers = fetch_answers_by_ids("stackoverflow", so_aids)
    print(f"  Fetched {len(so_answers)} accepted answers for Stack Overflow.")

    # 4. Extension C: Tag sensitivity analysis (total counts on Stack Overflow)
    print("\n[Step 4] Extension C: Fetching tag sensitivity counts on Stack Overflow...")
    sensitivity_queries = [
        ("Paper baseline: devops + architecture", "devops;architecture"),
        ("Paper baseline: devops + microservices", "devops;microservices"),
        ("Paper baseline: azure-devops + architecture", "azure-devops;architecture"),
        ("Paper baseline: azure-devops + microservices", "azure-devops;microservices"),
        ("Omitted tag: kubernetes + architecture", "kubernetes;architecture"),
        ("Omitted tag: docker + architecture", "docker;architecture"),
        ("Omitted tag: continuous-integration + architecture", "continuous-integration;architecture"),
        ("Omitted tag: continuous-delivery + architecture", "continuous-delivery;architecture"),
        ("Omitted tag: kubernetes + microservices", "kubernetes;microservices"),
        ("Omitted tag: docker + microservices", "docker;microservices"),
        ("Omitted tag: terraform + architecture", "terraform;architecture"),
    ]
    sensitivity_results = []
    for label, tag_expr in sensitivity_queries:
        cnt_hist = fetch_total_count("stackoverflow", tag_expr, todate=CUTOFF_TS)
        cnt_all = fetch_total_count("stackoverflow", tag_expr, todate=None)
        sensitivity_results.append(
            {
                "label": label,
                "tagged": tag_expr,
                "count_up_to_2021_06_30": cnt_hist,
                "count_all_time": cnt_all,
            }
        )
        print(f"    {label:52s} | <=2021-06: {cnt_hist:5d} | All-time: {cnt_all:5d}")

    # Save all raw outputs
    payload = {
        "metadata": {
            "fetched_at_utc": start_iso,
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "cutoff_date_utc": "2021-06-30T23:59:59Z",
            "cutoff_ts": CUTOFF_TS,
            "total_api_calls": API_CALLS,
            "devops_discovered_tags": devops_tags,
            "so_tag_pairs": so_tag_pairs,
        },
        "cited_posts": cited_fetched,
        "devops_se": {
            "questions": list(devops_posts.values()),
            "answers": devops_answers,
        },
        "stackoverflow": {
            "questions": list(so_posts.values()),
            "answers": so_answers,
        },
        "tag_sensitivity": sensitivity_results,
    }

    out_path = DATA_DIR / "stackexchange_snapshot.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"\n=== Fetch complete! Total API calls: {API_CALLS}. Saved to: {out_path} ===")


if __name__ == "__main__":
    main()
