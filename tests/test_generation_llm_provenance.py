from contextlib import nullcontext
import csv
import json
from pathlib import Path
import sys
from unittest.mock import Mock

from evaluation import provider_budget
from evaluation import run_generation_eval as runner
from evaluation.eval_utils import load_checkpoint, write_checkpoint


def answer(status):
    return {"answer": f"fixture {status}", "rag_trace": {
        "generation_mode": "gemini_generated" if status == "called" else "template_fallback",
        "gemini": {"status": status, "http_status": 400 if status == "error" else None},
    }}


def configure_cli(monkeypatch, tmp_path, sample_count, *args):
    source = tmp_path / "samples.jsonl"
    records = [{"id": f"sample-{i}", "group": "fixture", "question": f"Fixture {i}",
                "reference_answer": "Example", "expected_behavior": "answer"}
               for i in range(sample_count)]
    source.write_text("\n".join(json.dumps(row) for row in records), encoding="utf-8")
    out = tmp_path / "reports"
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("EVAL_OLLAMA_MODEL", "fixture-judge")
    monkeypatch.setattr(sys, "argv", [
        "run_generation_eval.py", "--golden-set", str(source), "--results-dir", str(out),
        "--judge", "ollama", "--mode", "auto", *args,
    ])
    monkeypatch.setattr(runner, "provider_limits", lambda *a, **k: nullcontext())
    return out


def test_mixed_run_reports_sources_and_excludes_fallback_from_judging(monkeypatch, tmp_path, capsys):
    out = configure_cli(monkeypatch, tmp_path, 3)
    generates = Mock(side_effect=[answer("error"), answer("called"), answer("circuit_open")])
    monkeypatch.setattr(runner, "generate_answer", generates)
    factory = Mock(return_value=(None, None, None, "mock"))
    monkeypatch.setattr(runner, "make_judges", factory)
    judged = []

    def judge(row, *args):
        judged.append(row["answer_source"])
        row["judge_scores"] = dict.fromkeys(runner.METRICS, 0.5)

    monkeypatch.setattr(runner, "judge_one", judge)
    assert runner.main() == 0
    captured = capsys.readouterr()
    files = json.loads(captured.out)
    report = json.loads(Path(files["json"]).read_text(encoding="utf-8"))
    rows = load_checkpoint(out / "generation_checkpoint.jsonl")
    assert sorted((row["answer_source"], row["llm_attempted"], row["llm_failed"]) for row in rows) == [
        ("llm", True, False), ("rules_fallback", False, False), ("rules_fallback", True, True),
    ]
    assert "CẢNH BÁO" in captured.err and "2/3" in captured.err
    assert report["metadata"]["answer_sources"]["llm_fraction"] == 1 / 3
    assert report["metadata"]["processed_sample_count"] == 3
    assert report["metadata"]["average_sample_time_ms"] >= 0
    assert report["judge_score_source"] == "llm" and report["judge_score_summary"]["faithfulness"]["N"] == 1
    assert judged == ["llm"] and factory.call_count == 1
    with Path(files["csv"]).open(encoding="utf-8-sig", newline="") as handle:
        assert {row["answer_source"] for row in csv.DictReader(handle)} == {"llm", "rules_fallback"}


def test_require_llm_stops_first_fallback_before_initializing_judge(monkeypatch, tmp_path, capsys):
    out = configure_cli(monkeypatch, tmp_path, 2, "--require-llm")
    generates = Mock(return_value=answer("error"))
    factory = Mock()
    monkeypatch.setattr(runner, "generate_answer", generates)
    monkeypatch.setattr(runner, "make_judges", factory)
    assert runner.main() == 1
    captured = capsys.readouterr()
    assert runner.REQUIRE_LLM_STOP in captured.err
    row, = load_checkpoint(out / "generation_checkpoint.jsonl")
    assert row["judge_status"] == "stopped_require_llm"
    assert row["judge_scores"] == {} and row["gemini_http_status"] == 400
    assert generates.call_count == 1 and not factory.called


def test_resume_discards_auto_checkpoint_with_unknown_source(monkeypatch, tmp_path):
    sample = {"id": "fixture", "group": "fixture", "question": "fixture", "reference_answer": "fixture",
              "expected_behavior": "answer"}
    checkpoint = tmp_path / "checkpoint.jsonl"
    write_checkpoint(checkpoint, [{"id": "fixture", "mode": "auto", "judge_model": "off",
                                   "golden_set_sha256": "hash", "generation_done": True,
                                   "judge_status": "done", "response": "unattributed"}])
    generate = Mock(return_value=answer("called"))
    monkeypatch.setattr(runner, "generate_answer", generate)
    rows, stop = runner.collect_samples(
        [sample], mode="auto", judge="off", judge_model="off", golden_hash="hash", engine=None,
        judges=(), budget=provider_budget.ProviderBudget(None), record_path=checkpoint,
        cache_path=tmp_path / "cache.json", resume=True,
    )
    assert generate.call_count == 1 and stop is None and rows[0]["answer_source"] == "llm"


def test_rpm_only_waits_for_remaining_interval_between_real_attempts(monkeypatch):
    now = [10.0]
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(provider_budget.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(provider_budget.time, "sleep", sleep)
    budget = provider_budget.ProviderBudget(None, rpm=10)
    budget.begin("stub", "first")
    now[0] += 4
    budget.begin("stub", "second")
    now[0] += 8
    budget.begin("stub", "last")
    assert waits == [2]


def test_cli_verified_templates_warn_and_report_separate_cohorts(monkeypatch, tmp_path, capsys):
    configure_cli(monkeypatch, tmp_path, 3, "--judge-verified-templates")
    template = {"answer": "Verified stock", "rag_trace": {
        "generation_mode": "verified_template", "gemini": {"status": "called"},
        "answer_verification": {"status": "replaced", "reasons": ["named_stock_template"]},
    }}
    monkeypatch.setattr(runner, "generate_answer",
                        Mock(side_effect=[answer("called"), template, answer("error")]))
    monkeypatch.setattr(runner, "make_judges", Mock(return_value=(None, None, None, "mock")))
    judged = []

    def judge(row, *args):
        judged.append(row["id"])
        value = 0.8 if runner.is_verified_template(row) else 0.5
        row["judge_scores"] = dict.fromkeys(runner.METRICS, value)

    monkeypatch.setattr(runner, "judge_one", judge)
    assert runner.main() == 0
    captured = capsys.readouterr()
    assert "CẢNH BÁO: 2/3" in captured.err
    assert "Template kiểm chứng được chấm riêng" in captured.err
    report = json.loads(Path(json.loads(captured.out)["json"]).read_text(encoding="utf-8"))
    assert report["verified_template_scoring_enabled"]
    assert report["metadata"]["answer_sources"]["verified_template_answers"] == 1
    assert judged == ["sample-0", "sample-1"]
    assert report["judge_score_summary"]["faithfulness"]["N"] == 1
    assert report["judge_score_summary"]["faithfulness"]["mean"] == 0.5
    assert report["verified_template_score_summary"]["faithfulness"]["N"] == 1
    assert report["verified_template_score_summary"]["faithfulness"]["mean"] == 0.8
    assert report["records"][2]["judge_status"] == "skipped_rules_fallback"
