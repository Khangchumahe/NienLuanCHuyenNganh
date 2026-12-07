"""Derive a development cohort without duplicated inputs; no model or DB calls."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.audit_datasets import input_key


def derive_cohort(rows):
    seen, ids, retained, removed = {}, set(), [], []
    for row in rows:
        sample_id = row["id"]
        if not isinstance(sample_id, str) or not sample_id.strip() or sample_id in ids:
            raise ValueError("Missing or duplicate sample ID: " + str(sample_id))
        ids.add(sample_id)
        key = input_key(row)
        if key not in seen:
            seen[key] = row
            retained.append(row)
            continue
        first = seen[key]
        # Do not silently reconcile conflicting references or metadata.
        if {k: v for k, v in first.items() if k != "id"} != {
            k: v for k, v in row.items() if k != "id"
        }:
            raise ValueError(f"Conflicting duplicate input: {first['id']} / {sample_id}")
        removed.append({"removed_id": sample_id, "retained_id": first["id"]})
    if not retained:
        raise ValueError("Empty generation cohort")
    return retained, removed


def prepare(source, output_dir):
    source_bytes = source.read_bytes()
    rows = [json.loads(line) for line in source_bytes.decode("utf-8-sig").splitlines() if line.strip()]
    retained, removed = derive_cohort(rows)
    content = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                      for row in retained).encode("utf-8")
    manifest = {
        "protocol": "exact-input-dedup-t2-v1", "cohort": "development_unreviewed",
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "cohort_sha256": hashlib.sha256(content).hexdigest(),
        "source_N": len(rows), "retained_N": len(retained), "removed_N": len(removed),
        "removed": removed,
        "groups": dict(Counter(row["group"] for row in retained)),
        "reviewed_by_present": sum(bool(row.get("reviewed_by")) for row in retained),
        "policy": "Keep first identical input only when all other fields except ID agree. No score-based selection.",
    }
    # Require a new directory so no original data or prior artifact can be overwritten.
    output_dir.mkdir(parents=True, exist_ok=False)
    (output_dir / "golden_unique.jsonl").write_bytes(content)
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    with (output_dir / "review_queue.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["id", "group", "question", "history", "user_context", "reference_answer",
                  "expected_behavior", "expected_product_ids", "expected_skus", "reviewed_by",
                  "review_decision", "proposed_reference", "review_notes"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in retained:
            values = {key: row.get(key, "") for key in fields[:-3]}
            for key, value in values.items():
                if isinstance(value, (list, dict)):
                    values[key] = json.dumps(value, ensure_ascii=False)
                # Guard spreadsheet formula interpretation of untrusted text.
                elif isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                    values[key] = "'" + value
            writer.writerow(values)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "evaluation/data/golden_set.jsonl")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = prepare(args.source, args.output_dir)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
