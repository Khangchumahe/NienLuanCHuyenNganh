import json

import pytest

from evaluation.audit_datasets import audit, duplicates, input_key
from evaluation.run_heldout_eval import ROOT, RERUN_LABEL, known_exposure, question_fingerprints, reserve_run


def test_historical_audit_reports_overlaps_without_rewriting_data():
    data = ROOT / "evaluation/data"
    before = (data / "golden_set.jsonl").read_bytes()
    report = audit(data)
    golden = report["datasets"]["golden_set"]
    assert golden["N"] == 100
    assert golden["reviewed_by_present"] == 0
    assert sum(len(group) - 1 for group in golden["identical_input_duplicates"]) == 6
    overlap = next(row for row in report["cross_dataset_overlap"]
                   if row["left"] == "heldout_new_42" and row["right"] == "heldout_final")
    assert overlap["matching_right_rows"] == 42
    assert (data / "golden_set.jsonl").read_bytes() == before


def test_different_conversation_context_is_not_an_identical_input():
    rows = [{"id": "a", "question": "Mẫu này còn không?", "history": [{"content": "Áo A"}]},
            {"id": "b", "question": "Mẫu này còn không?", "history": [{"content": "Áo B"}]}]
    assert duplicates(rows, input_key) == []


def test_known_historical_questions_cannot_be_renamed_to_fresh_cohort(tmp_path):
    data = ROOT / "evaluation/data"
    row = json.loads((data / "heldout_new_42.jsonl").read_text(encoding="utf-8").splitlines()[0])
    exposure = known_exposure([{**row, "id": "new-name"}], data)
    assert exposure["heldout_new_42"] == exposure["heldout_final"] == 1
    entry = {"golden_set_sha256": "different-file", "known_exposure": exposure}
    with pytest.raises(ValueError, match="rerun-reason"):
        reserve_run(tmp_path / "runs.jsonl", entry)
    assert reserve_run(tmp_path / "runs.jsonl", entry, "historical regression")["run_label"] == RERUN_LABEL


def test_runlog_detects_question_overlap_even_when_file_hash_changes(tmp_path):
    log = tmp_path / "runs.jsonl"
    first = {"golden_set_sha256": "first", "question_fingerprints": question_fingerprints([
        {"question": "Áo nam còn hàng?"}, {"question": "Mẫu mới"}])}
    second = {"golden_set_sha256": "second", "question_fingerprints": question_fingerprints([
        {"question": "ao nam con hang!"}])}
    assert reserve_run(log, first)["run_label"] == "FROZEN"
    with pytest.raises(ValueError, match="rerun-reason"):
        reserve_run(log, second)
    assert reserve_run(log, second, "overlap")["run_label"] == RERUN_LABEL


def test_dev_v5_is_checked_by_validator(tmp_path, monkeypatch, capsys):
    import sys
    from evaluation import run_heldout_eval as cli
    data = ROOT / "evaluation/data"
    row = json.loads((data / "dev_v5.jsonl").read_text(encoding="utf-8").splitlines()[0])
    candidate = tmp_path / "candidate.jsonl"
    candidate.write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["run_heldout_eval.py", "--validate-only", str(candidate)])
    assert cli.main() == 2
    assert "trùng chính xác" in capsys.readouterr().out
