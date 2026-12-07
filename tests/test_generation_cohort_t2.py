import json

import pytest

from evaluation.prepare_generation_cohort import ROOT, derive_cohort, prepare
from evaluation.run_generation_eval import METRICS, evaluation_coverage


def test_historical_generation_cohort_is_deterministic_and_preserves_source(tmp_path):
    source = ROOT / "evaluation/data/golden_set.jsonl"
    original = source.read_bytes()
    first = prepare(source, tmp_path / "first")
    second = prepare(source, tmp_path / "second")
    assert first == second
    assert first["source_N"] == 100 and first["retained_N"] == 94
    assert first["removed_N"] == 6 and first["groups"]["followup"] == 4
    assert first["reviewed_by_present"] == 0
    assert source.read_bytes() == original
    assert (tmp_path / "first/golden_unique.jsonl").read_bytes() == (tmp_path / "second/golden_unique.jsonl").read_bytes()
    retained = [json.loads(line) for line in (tmp_path / "first/golden_unique.jsonl").read_text(encoding="utf-8").splitlines()]
    original_rows = {row["id"]: row for row in map(json.loads, original.decode("utf-8-sig").splitlines())}
    assert all(row == original_rows[row["id"]] for row in retained)


def test_conflicting_reference_is_not_silently_deduplicated():
    row = {"id": "a", "question": "Fixture", "reference_answer": "A"}
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        derive_cohort([row, {**row, "id": "b", "reference_answer": "B"}])


def test_same_question_different_history_is_retained():
    row = {"id": "a", "question": "Fixture", "history": [{"content": "A"}]}
    rows = [row, {**row, "id": "b", "history": [{"content": "B"}]}]
    assert derive_cohort(rows) == (rows, [])


def test_cohort_never_overwrites_existing_directory(tmp_path):
    source = ROOT / "evaluation/data/golden_set.jsonl"
    with pytest.raises(FileExistsError):
        prepare(source, tmp_path)


@pytest.mark.parametrize("enabled", [False, True])
def test_coverage_separates_eligible_missing_and_fallback(enabled):
    samples = [{"id": str(i), "group": "a" if i < 2 else "b"} for i in range(4)]
    rows = [
        {"id": "0", "generation_done": True, "answer_source": "llm",
         "judge_scores": {"faithfulness": 0.0, "context_recall": float("nan")}},
        {"id": "1", "generation_done": True, "answer_source": "rules_fallback",
         "answer_verification": {"status": "replaced"}, "judge_scores": dict.fromkeys(METRICS, 0.8)},
        {"id": "2", "generation_done": True, "answer_source": "rules_fallback", "judge_scores": {}},
    ]
    report = evaluation_coverage(samples, rows, "auto", "ollama", enabled)
    total = report["all"]
    assert total["selected_N"] == 4 and total["generated_N"] == 3 and total["not_generated_N"] == 1
    assert total["judge_eligible_N"] == (2 if enabled else 1)
    assert total["all_metrics_complete_N"] == int(enabled)
    assert total["metrics"]["faithfulness"]["scored_N"] == 1 + int(enabled)
    assert total["metrics"]["context_recall"]["scored_N"] == int(enabled)
    assert report["by_group"]["b"]["judge_eligible_N"] == 0
    assert report["by_group"]["b"]["metrics"]["faithfulness"]["eligible_fraction_scored"] is None
