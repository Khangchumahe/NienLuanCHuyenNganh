"""Diagnostic Ollama-only rejudging of a saved response; never regenerate answers."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation import run_generation_eval as runner
from evaluation.provider_budget import ProviderBudget, provider_limits


def prepare_replay(source, sample_id, metric):
    content = source.read_bytes()
    document = json.loads(content.decode("utf-8-sig"))
    rows = [row for row in document["records"] if row.get("id") == sample_id]
    if len(rows) != 1 or not rows[0].get("generation_done"):
        raise ValueError("Need exactly one saved, generated sample.")
    row = rows[0]
    if metric not in runner.METRICS:
        raise ValueError("Unknown metric.")
    for key in ("question", "response", "reference_answer"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError("Missing saved " + key)
    if not isinstance(row.get("retrieved_contexts"), list) or not all(
        isinstance(item, str) for item in row["retrieved_contexts"]
    ):
        raise ValueError("Missing or invalid saved retrieved_contexts.")
    # Deliberately isolate the new score from the historical scores.
    replay_row = {key: row[key] for key in
                  ("id", "question", "response", "reference_answer", "retrieved_contexts")}
    replay_row["judge_scores"] = {}
    metadata = document["metadata"]
    old_score = (row.get("judge_scores") or {}).get(metric)
    if type(old_score) not in (int, float) or not math.isfinite(old_score):
        old_score = None
    report = {
        "protocol": "ollama-metric-diagnostic-v1",
        "source_sha256": hashlib.sha256(content).hexdigest(),
        "source_sample_id": sample_id,
        "source_answer_source": row.get("answer_source"),
        "source_generation_signature": metadata.get("generation_signature"),
        "source_judge_signature": metadata.get("judge_signature"),
        "source_judge_model": metadata.get("judge_model"),
        "source_embedding_model": metadata.get("embedding_model"),
        "source_timeout_seconds": metadata.get("judge_timeout_seconds"),
        "metric": metric,
        "original_score": old_score,
        "original_metric_error": (row.get("metric_errors") or {}).get(metric),
        "note": "Diagnostic only; do not replace or merge with historical scores.",
    }
    return replay_row, report


def replay(source, sample_id, metric, output, max_calls=16, rpm=10, trace_relevancy=False):
    if output.exists():
        raise FileExistsError("Output already exists; choose a new diagnostic file.")
    if max_calls < 1 or rpm < 1:
        raise ValueError("max_calls and rpm must be positive.")
    row, report = prepare_replay(source, sample_id, metric)
    if trace_relevancy:
        if metric != "response_relevancy":
            raise ValueError("--trace-relevancy requires response_relevancy.")
        row["capture_relevancy_trace"] = True
        report["relevancy_trace_requested"] = True
    model = runner.configured_judge_model("ollama")
    embedding = os.environ.get("EVAL_EMBEDDING_MODEL", "").strip()
    if not model or not embedding:
        raise ValueError("Set EVAL_OLLAMA_MODEL and EVAL_EMBEDDING_MODEL.")
    base = urlparse(os.environ.get("EVAL_OLLAMA_BASE_URL", "http://localhost:11434"))
    if base.scheme not in ("http", "https") or base.hostname not in ("127.0.0.1", "localhost", "::1") or base.username or base.password:
        raise ValueError("Replay requires a local loopback Ollama endpoint.")
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    report.update(
        run_at_utc=datetime.now(timezone.utc).isoformat(),
        judge="ollama", judge_model=model, embedding_model=embedding,
        judge_timeout_seconds=runner.configured_judge_timeout(),
        judge_signature=runner.evaluation_judge_signature("ollama", model),
        evaluation_source_signature=runner.evaluation_source_signature(),
        max_calls=max_calls, rpm=rpm,
    )
    budget = ProviderBudget(max_calls, rpm)
    try:
        with provider_limits(budget, native_gemini=False, judge="ollama"):
            llm, embeddings, llama_llm, _ = runner.make_judges("ollama")
            runner.judge_one(row, llm, embeddings, llama_llm, budget, selected_metrics=[metric])
            budget.check()
    except Exception as exc:
        report["run_error_type"] = type(exc).__name__
    score = row["judge_scores"].get(metric)
    valid = type(score) in (int, float) and math.isfinite(score)
    report.update(diagnostic_score=score if valid else None,
                  metric_error=(row.get("metric_errors") or {}).get(metric),
                  status="complete" if valid and "run_error_type" not in report else "incomplete",
                  provider_usage=budget.snapshot())
    if trace_relevancy:
        report["relevancy_trace"] = row.get("relevancy_trace", {})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sample-id", required=True)
    parser.add_argument("--metric", choices=runner.METRICS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-llm-calls", type=int, default=16)
    parser.add_argument("--rpm", type=int, default=10)
    parser.add_argument("--trace-relevancy", action="store_true",
                        help="Record generated questions, noncommittal flags and similarities for diagnostics.")
    args = parser.parse_args()
    try:
        report = replay(args.source, args.sample_id, args.metric, args.output,
                        args.max_llm_calls, args.rpm, args.trace_relevancy)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["status"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
