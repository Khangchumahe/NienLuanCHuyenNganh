"""Provider quota fallback must not silently complete an evaluation sample."""
from unittest.mock import Mock
import json

import pytest

from evaluation import run_generation_eval as runner
from evaluation.provider_budget import ProviderBudget


def response(source, status=200):
    trace = {
        "generation_mode": ("gemini_generated" if source == "llm" else
                            "verified_template" if source == "template" else "template_fallback"),
        "gemini": {"status": "error" if status == 429 else "called",
                   "http_status": status},
    }
    if source == "template":
        trace["answer_verification"] = {"status": "replaced"}
    return {"answer": "Fixture response", "rag_trace": trace}


def test_quota_fallback_stops_and_resume_keeps_completed_llm_and_templates(tmp_path, monkeypatch):
    samples = [{"id": str(i), "group": "fixture", "question": f"Fixture {i}",
                "reference_answer": "Reference", "expected_behavior": "answer"} for i in range(4)]
    generate = Mock(side_effect=[response("llm"), response("template"), response("fallback", 429)])
    monkeypatch.setattr(runner, "generate_answer", generate)
    judged = []
    def judge(row, *args):
        judged.append(row["id"])
        row["judge_scores"] = dict.fromkeys(runner.METRICS, 0.5)
    monkeypatch.setattr(runner, "judge_one", judge)
    kwargs = dict(mode="auto", judge="ollama", judge_model="fixture", golden_hash="fixture",
                  engine=None, judges=(None,None,None), record_path=tmp_path/"checkpoint.jsonl",
                  cache_path=tmp_path/"cache.json", judge_verified_templates=True,
                  stop_on_gemini_quota=True)
    rows, stop = runner.collect_samples(samples, budget=ProviderBudget(None), **kwargs)
    assert stop == runner.GEMINI_QUOTA_STOP
    assert generate.call_count == 3 and judged == ["0", "1"]
    assert rows[2]["judge_status"] == "stopped_quota"
    assert rows[2]["gemini_http_status"] == 429
    assert not rows[2]["generation_done"] and rows[2]["response"] == ""
    assert runner.summarize_answer_sources(rows)["generated_samples"] == 2
    assert runner.evaluation_coverage(samples, rows, "auto", "ollama", True)["all"]["not_generated_N"] == 2
    generate = Mock(side_effect=[response("llm"), response("llm")])
    monkeypatch.setattr(runner, "generate_answer", generate)
    resumed, stop = runner.collect_samples(samples, budget=ProviderBudget(None), resume=True, **kwargs)
    assert stop is None and generate.call_count == 2
    assert judged == ["0", "1", "2", "3"]
    assert resumed[:2] == rows[:2]
    assert all(row["generation_done"] for row in resumed)


def test_quota_flag_does_not_stop_verified_template(tmp_path, monkeypatch):
    sample = {"id": "t", "group": "fixture", "question": "SKU", "reference_answer": "Reference",
              "expected_behavior": "answer"}
    monkeypatch.setattr(runner, "generate_answer", lambda *args: response("template"))
    monkeypatch.setattr(runner, "judge_one", lambda row, *args: row.update(judge_scores=dict.fromkeys(runner.METRICS, 0.5)))
    rows, stop = runner.collect_samples([sample], mode="auto", judge="ollama", judge_model="fixture",
        golden_hash="fixture", engine=None, judges=(None,None,None), budget=ProviderBudget(None),
        record_path=tmp_path/"checkpoint.jsonl", cache_path=tmp_path/"cache.json",
        judge_verified_templates=True, stop_on_gemini_quota=True)
    assert stop is None and rows[0]["judge_status"] == "done"
    assert runner.is_verified_template(rows[0])


def test_quota_guard_requires_key_before_any_provider_setup(tmp_path, monkeypatch, capsys):
    import sys
    source = tmp_path/"source.jsonl"
    source.write_text(json.dumps({"id":"t", "group":"fixture", "question":"Fixture",
        "reference_answer":"Reference", "expected_behavior":"answer"}), encoding="utf-8")
    out = tmp_path/"output"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["run_generation_eval.py", "--golden-set", str(source),
        "--results-dir", str(out), "--mode", "auto", "--judge", "ollama", "--stop-on-gemini-quota"])
    with pytest.raises(SystemExit) as error:
        runner.main()
    assert error.value.code == 2 and "GEMINI_API_KEY" in capsys.readouterr().err
    assert not out.exists()
