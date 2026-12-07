import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from evaluation.run_production_retrieval_eval import cap_candidates, chat_row, paired_cap_effect


def test_cap_ablation_only_changes_candidate_pool():
    result = {"status": "OK", "products": [{"id": i} for i in range(8)], "count": 8}
    capped = cap_candidates(lambda **filters: result, category="áo")
    assert capped["count"] == 5
    assert capped["products"] == result["products"][:5]
    assert len(result["products"]) == 8


def test_benchmark_does_not_silently_score_fallback_as_structured():
    with pytest.raises(RuntimeError, match="unexpectedly fell back"):
        chat_row({"rag_trace": {"gemini": {"status": "error"}}})


def test_paired_effect_includes_misses():
    from evaluation.run_retrieval_eval import score
    rows = []
    for mode, ids in [("structured_cap5", []), ("structured_full", [7])]:
        rows.append({"id": "fixture", "mode": mode, "system_ranked_ids": ids,
                     "broad_at3": score(ids, [7], 3), "strict_at3": score(ids, [7], 3)})
    effect = paired_cap_effect(rows)
    assert effect["rankings_changed"] == 1
    assert effect["broad_at3"]["recall"]["mean_difference"] == 1


def test_production_benchmark_cli_on_temp_catalog(tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = {**os.environ, "APP_ENV": "evaluation",
           "AURA_DB_PATH": str(tmp_path / "marker.sqlite"),
           "GEMINI_API_KEY": "mock-must-not-be-used"}
    out = tmp_path / "results"
    run = subprocess.run([sys.executable, str(root / "evaluation/run_production_retrieval_eval.py"),
                          "--sample", "8", "--results-dir", str(out)],
                         cwd=root, env=env, capture_output=True, encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stderr
    report = json.loads(run.stdout)
    artifact = json.loads(Path(report["json"]).read_text(encoding="utf-8"))
    assert artifact["metadata"]["N"] == 8
    assert artifact["metadata"]["provider_calls"] == 0
    assert len(artifact["records"]) == 32
    assert set(artifact["metrics"]) == {"sql_rules", "local_chat", "structured_cap5", "structured_full"}
    assert all(len(row["system_ranked_ids"]) <= 3 for row in artifact["records"])
    assert all(row["analysis_path"] in ("fixed_stub", "skipped_clarification")
               for row in artifact["records"] if row["mode"].startswith("structured"))
    assert not (tmp_path / "marker.sqlite").exists()
    assert "mock-must-not-be-used" not in Path(report["json"]).read_text(encoding="utf-8")
