"""Read-only corpus audit; no retrieval, provider, or database access."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.run_heldout_eval import normalize_question

DATASETS = (
    "golden_set", "retrieval_set_v4", "dev_v5",
    "heldout_set_v1", "heldout_new_42", "heldout_final",
)


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def input_key(row):
    # Preserve exact conversation content and user context. Accent-folding
    # is useful for candidate overlap, but not sufficient for deduplication.
    return json.dumps([row["question"], row.get("history", []),
                       row.get("user_context"), row.get("product_id"),
                       row.get("recent_product_ids", [])],
                      ensure_ascii=False, sort_keys=True)


def duplicates(rows, key):
    buckets = defaultdict(list)
    for row in rows:
        buckets[key(row)].append(row["id"])
    return [ids for ids in buckets.values() if len(ids) > 1]


def audit(data_dir):
    datasets = {}
    report = {"datasets": {}, "cross_dataset_overlap": [], "review_queue": []}
    for name in DATASETS:
        path = data_dir / (name + ".jsonl")
        rows = read_rows(path)
        datasets[name] = rows
        report["datasets"][name] = {
            "N": len(rows),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "groups": dict(Counter(row.get("group", "unknown") for row in rows)),
            "actions": dict(Counter(row.get("expected_action", row.get("expected_behavior", "unknown")) for row in rows)),
            "reviewed_by_present": sum(bool(row.get("reviewed_by")) for row in rows),
            "normalized_question_duplicates": duplicates(rows, lambda row: normalize_question(row["question"])),
            "identical_input_duplicates": duplicates(rows, input_key),
            "duplicate_ids": duplicates(rows, lambda row: row["id"]),
        }
        if name == "golden_set":
            for row in rows:
                report["review_queue"].append({
                    "id": row["id"], "group": row["group"], "question": row["question"],
                    "history": row.get("history", []), "reference_answer": row.get("reference_answer"),
                    "expected_behavior": row.get("expected_behavior"),
                    "reviewed_by": row.get("reviewed_by"),
                })
    for i, left in enumerate(DATASETS):
        left_keys = {normalize_question(row["question"]) for row in datasets[left]}
        for right in DATASETS[i + 1:]:
            matches = [row["id"] for row in datasets[right]
                       if normalize_question(row["question"]) in left_keys]
            report["cross_dataset_overlap"].append({"left": left, "right": right,
                                                   "matching_right_rows": len(matches),
                                                   "right_ids": matches})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "evaluation/data")
    args = parser.parse_args()
    print(json.dumps(audit(args.data_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
