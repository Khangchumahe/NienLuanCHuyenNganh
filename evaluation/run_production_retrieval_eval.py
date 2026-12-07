"""Compare production retrieval paths offline; neither analysis nor generation calls an LLM."""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.safety import require_explicit_temp_db
from evaluation.eval_utils import select_samples
from evaluation.run_retrieval_eval import decision_metrics, score, _mean_ci, paired_bootstrap_ci

TOP_K = 3
MODES = ("sql_rules", "local_chat", "structured_cap5", "structured_full")


def fixed_analysis(question, history, profile):
    """A deliberately minimal stub. The real pipeline parses the raw question.

    No dataset labels, reference IDs, answer or group enter this function.
    It does NOT estimate the accuracy of actual Gemini intent extraction.
    """
    return {"intent": "product_search"}


def cap_candidates(search, **filters):
    result = search(**filters)
    candidates = result.get("products", [])
    return {**result, "products": candidates[:5], "count": min(len(candidates), 5)}


def chat_row(result):
    trace = result.get("rag_trace", {})
    ranked = [int(card["id"]) for card in result.get("recommended_products", [])]
    if len(ranked) > TOP_K or len(ranked) != len(set(ranked)):
        raise ValueError("Production cards must be unique and limited to Top-3")
    outcome = str(trace.get("outcome") or "")
    intent = trace.get("intent")
    status = trace.get("gemini", {}).get("status")
    if status in ("error", "circuit_open", "unavailable"):
        raise RuntimeError("Structured benchmark unexpectedly fell back: " + str(status))
    context = trace.get("augmented_prompt") or ""
    try:
        context = json.loads(context)
    except (ValueError, TypeError):
        context = {}
    verified = context.get("verified_search", {}) if isinstance(context, dict) else {}
    return {
        "system_ranked_ids": ranked,
        "actual_action": "answer" if ranked else "clarify"
        if outcome.startswith("CLARIFY") or intent == "CLARIFY" else "no_match",
        "system_status": outcome,
        "intent": intent,
        "candidate_count": verified.get("candidate_count"),
        "analysis_path": "skipped_clarification" if status == "skipped_clarification"
        else "fixed_stub" if status == "called" else "local",
    }


def sql_baseline(sample):
    from services.agentic_tools import db_search_products_from_rules, db_suggest_outfit, outfit_request_tail
    # Preserve v4's historical SQL baseline, which is given the outfit base.
    # Neither production chat path receives this oracle input.
    if sample["group"] == "outfit" and sample["labels"].get("base_product"):
        result = db_suggest_outfit(sample["labels"]["base_product"],
                                   companion_request=outfit_request_tail(sample["question"]))
        status = "OK" if result.get("products") else "NO_MATCH"
    elif sample["group"] == "outfit" and sample.get("base_product_id") is not None:
        result, status = {}, "NO_MATCH"
    else:
        result = db_search_products_from_rules(sample["question"], limit=TOP_K)
        status = result["status"]
    ranked = [int(row["id"]) for row in result.get("products", [])]
    return {"system_ranked_ids": ranked,
            "actual_action": "answer" if ranked else "clarify" if status == "CLARIFY" else "no_match",
            "system_status": status, "intent": None, "candidate_count": None,
            "analysis_path": "sql_rules"}


def references(conn, sample):
    from evaluation.build_retrieval_set_v3 import eligible
    if sample["expected_action"] == "clarify":
        relevant, strict = [], []
    else:
        relevant = eligible(conn, sample["labels"], sample.get("base_product_id"))
        strict = eligible(conn, sample["labels"], sample.get("base_product_id"), strict=True)
    if sorted(relevant) != sorted(sample["relevant_ids"]) or sorted(strict) != sorted(sample["strict_relevant_ids"]):
        raise ValueError("Frozen reference differs from independent SQL: " + sample["id"])
    return relevant, strict


def run_one(sample, relevant, strict, mode, local, structured, full_search):
    question = sample["question"]
    started = perf_counter()
    if mode == "sql_rules":
        row = sql_baseline(sample)
    elif mode == "local_chat":
        row = chat_row(local._chat_with_local(question))
    else:
        if mode == "structured_cap5":
            with patch("services.agentic_rag._search_catalog_candidates",
                       side_effect=lambda **filters: cap_candidates(full_search, **filters)):
                result = structured.chat_with_agent(question)
        else:
            result = structured.chat_with_agent(question)
        row = chat_row(result)
    elapsed = (perf_counter() - started) * 1000
    ranked = row["system_ranked_ids"]
    return {"id": sample["id"], "group": sample["group"], "question": question,
            "mode": mode, "expected_action": sample["expected_action"],
            "relevant_ids": relevant, "strict_relevant_ids": strict,
            **row, "latency_ms": round(elapsed, 3),
            "broad_at3": score(ranked, relevant, TOP_K) if relevant else None,
            "strict_at3": score(ranked, strict, TOP_K) if strict else None}


def cohort_metrics(rows):
    result = decision_metrics(rows)
    # Include all samples with nonempty references, including retrieval misses.
    for key in ("broad_at3", "strict_at3"):
        result[key] = {metric: _mean_ci([row[key][metric] for row in rows if row[key] is not None],
                                       "hit@3" if metric == "hit_rate" else metric)
                       for metric in ("hit_rate", "mrr", "ndcg", "precision", "recall")}
    result["analysis_paths"] = dict(Counter(row["analysis_path"] for row in rows))
    times = [row["latency_ms"] for row in rows]
    result["mean_latency_ms"] = sum(times) / len(times) if times else None
    return result


def paired_cap_effect(rows):
    # Same query, same analysis stub, same SQL filters, same Top-3;
    # only the pool presented to cosine is capped differently.
    baseline = {row["id"]: row for row in rows if row["mode"] == "structured_cap5"}
    full = {row["id"]: row for row in rows if row["mode"] == "structured_full"}
    if baseline.keys() != full.keys():
        raise ValueError("Incomplete paired cohort")
    changed = sum(baseline[k]["system_ranked_ids"] != full[k]["system_ranked_ids"] for k in full)
    result = {"N": len(full), "rankings_changed": changed}
    for scope in ("broad_at3", "strict_at3"):
        result[scope] = {}
        for metric in ("recall", "precision", "mrr", "ndcg", "hit_rate"):
            diffs = [full[k][scope][metric] - baseline[k][scope][metric] for k in full
                     if full[k][scope] is not None and baseline[k][scope] is not None]
            result[scope][metric] = {"N": len(diffs),
                                     "mean_difference": sum(diffs) / len(diffs) if diffs else None,
                                     "paired_bootstrap_95pct": paired_bootstrap_ci(diffs)}
    return result


def git_head():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main():
    require_explicit_temp_db()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--golden-set", type=Path, default=ROOT / "evaluation/data/retrieval_set_v4.jsonl")
    parser.add_argument("--sample", type=int)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "evaluation/results")
    args = parser.parse_args()
    if args.sample is not None and args.sample < 1:
        parser.error("--sample must be positive")
    data = args.golden_set.read_bytes()
    samples = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    if not samples or len({row["id"] for row in samples}) != len(samples):
        parser.error("Expected a nonempty unique-ID retrieval set")
    if any(not {"expected_action", "strict_relevant_ids", "labels", "relevant_ids"} <= row.keys()
           for row in samples):
        parser.error("Expected modern v3/v4 retrieval labels")
    selected = select_samples(samples, args.sample)

    # CLI-only evaluation: no credentials, no dotenv, no real DB.
    os.environ.update(APP_ENV="evaluation", PYTHON_DOTENV_DISABLED="1",
                      GEMINI_API_KEY="", GOOGLE_API_KEY="", CHATBOT_MODE="rules",
                      AURA_SKIP_AUTO_BACKUP="1", DISABLE_ORDER_EXPIRY_SCHEDULER="1")
    rows = []
    with tempfile.TemporaryDirectory(prefix="aura-production-retrieval-") as folder:
        db_path = Path(folder) / "seed.sqlite"
        os.environ["AURA_DB_PATH"] = str(db_path)
        from seed_products import seed_catalog
        seed_catalog(db_path, write_index_html=False, image_dir=Path(folder) / "images")
        from database import db
        db.DB_PATH = str(db_path)
        from services import agentic_rag
        from services.rag_engine import rag_service
        rag_service.sync_knowledge_base()
        from evaluation.run_generation_eval import evaluation_source_signature
        source_hash = evaluation_source_signature()
        local = agentic_rag.AgenticRAGEngine()
        structured = agentic_rag.AgenticRAGEngine()
        assert local.client is None and structured.client is None
        structured.client = object()
        structured._analyze_request = fixed_analysis
        structured._generate_answer = lambda *args: "Offline retrieval only."
        full_search = agentic_rag._search_catalog_candidates
        with closing(db.get_db_connection()) as conn:
            seed_rows = [tuple(row) for row in conn.execute("""
                SELECT p.id,p.name,c.name,p.price,p.discount_price,p.material,p.style,p.size_guide,
                       p.description,p.is_published,v.sku,v.color,v.size,v.stock_quantity
                FROM products p JOIN categories c ON c.id=p.category_id
                LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id
            """)]
            seed_hash = hashlib.sha256(json.dumps(seed_rows, ensure_ascii=False).encode()).hexdigest()
            for sample in selected:
                relevant, strict = references(conn, sample)
                for mode in MODES:
                    rows.append(run_one(sample, relevant, strict, mode, local, structured, full_search))

    metrics = {}
    for mode in MODES:
        cohort = [row for row in rows if row["mode"] == mode]
        metrics[mode] = {
            "all": cohort_metrics(cohort),
            "search": cohort_metrics([row for row in cohort if row["group"] not in ("outfit", "decision")]),
            "outfit": cohort_metrics([row for row in cohort if row["group"] == "outfit"]),
            "decision": cohort_metrics([row for row in cohort if row["group"] == "decision"]),
        }
    metadata = {
        "protocol": "production-retrieval-r2-v1",
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": git_head(), "python": sys.version.split()[0], "source_sha256": source_hash,
        "golden_set_sha256": hashlib.sha256(data).hexdigest(), "seed_catalog_sha256": seed_hash,
        "N": len(selected), "N_dataset": len(samples), "top_k": TOP_K, "provider_calls": 0,
        "cohort": "development; not independent held-out",
        "analysis": "fixed product_search stub; raw question and production parser only",
        "generation": "stub; not evaluated",
        "sql_rules_outfit": "historical baseline receives labeled base; chat modes never receive labels",
        "cap5": "ablation of candidate cutoff only, not an exact replay of old source",
        "latency": "local processing only; not provider latency; fixed sequential mode order",
        "score_definition": "representative product IDs; precision@3 denominator=3; nonempty reference cohorts include misses",
        "bootstrap_replicates": 2000, "random_seed": 0,
    }
    payload = {"metadata": metadata, "metrics": metrics, "paired_cap_effect": paired_cap_effect(rows), "records": rows}
    args.results_dir.mkdir(parents=True, exist_ok=True)
    stem = "production_retrieval_r2_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    jf, cf = (args.results_dir / (stem + ext) for ext in (".json", ".csv"))
    jf.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    fields = sorted({key for row in rows for key in row})
    with cf.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict))
                             else value for key, value in row.items()})
    print(json.dumps({"json": str(jf), "csv": str(cf), "metadata": metadata,
                      "summary": {mode: {k: v["all"][k] for k in
                                         ("coverage", "action_accuracy", "answered_precision",
                                          "answered_strict_precision", "broad_at3", "strict_at3")}
                                  for mode, v in metrics.items()},
                      "paired_cap_effect": payload["paired_cap_effect"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
