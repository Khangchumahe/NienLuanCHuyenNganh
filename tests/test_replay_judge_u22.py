import json
from contextlib import nullcontext

import pytest

from evaluation import replay_judge_metric as replay


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "saved.json"
    path.write_text(json.dumps({"metadata": {"generation_signature": "gen", "judge_signature": "judge"},
        "records": [{"id": "outfit-01", "generation_done": True, "question": "Question",
        "response": "Saved answer", "reference_answer": "Reference", "retrieved_contexts": ["Evidence"],
        "answer_source": "llm", "judge_scores": {"faithfulness": None, "response_relevancy": 0.0},
        "metric_errors": {"faithfulness": "TimeoutError"}}]}), encoding="utf-8")
    return path


def test_replay_uses_only_saved_input_and_ollama(source, tmp_path, monkeypatch):
    before = source.read_bytes()
    monkeypatch.setenv("EVAL_OLLAMA_MODEL", "fixture-judge")
    monkeypatch.setenv("EVAL_EMBEDDING_MODEL", "fixture-embed")
    monkeypatch.setenv("EVAL_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(replay.runner, "evaluation_source_signature", lambda: "source")
    calls = []
    def limits(budget, **kwargs):
        assert kwargs == {"native_gemini": False, "judge": "ollama"}
        return nullcontext()
    monkeypatch.setattr(replay, "provider_limits", limits)
    monkeypatch.setattr(replay.runner, "make_judges", lambda kind: (None, None, None, kind))
    def judge(row, *args, selected_metrics):
        assert row["response"] == "Saved answer" and row["retrieved_contexts"] == ["Evidence"]
        assert row["judge_scores"] == {}
        calls.extend(selected_metrics)
        row["judge_scores"]["faithfulness"] = 0.75
    monkeypatch.setattr(replay.runner, "judge_one", judge)
    monkeypatch.setattr(replay.runner, "generate_answer", lambda *a: pytest.fail("Gemini generation"))
    output = tmp_path / "diagnostic.json"
    report = replay.replay(source, "outfit-01", "faithfulness", output)
    assert calls == ["faithfulness"]
    assert report["original_score"] is None and report["original_metric_error"] == "TimeoutError"
    assert report["diagnostic_score"] == 0.75 and report["status"] == "complete"
    assert json.loads(output.read_text(encoding="utf-8")) == report
    assert source.read_bytes() == before


def test_replay_preserves_zero_as_original_score(source):
    _, report = replay.prepare_replay(source, "outfit-01", "response_relevancy")
    assert report["original_score"] == 0.0


def test_replay_refuses_overwrite(source):
    with pytest.raises(FileExistsError):
        replay.replay(source, "outfit-01", "faithfulness", source)


def test_replay_refuses_nonlocal_endpoint(source, tmp_path, monkeypatch):
    monkeypatch.setenv("EVAL_OLLAMA_MODEL", "fixture")
    monkeypatch.setenv("EVAL_EMBEDDING_MODEL", "fixture")
    monkeypatch.setenv("EVAL_OLLAMA_BASE_URL", "https://example.com")
    with pytest.raises(ValueError, match="loopback"):
        replay.replay(source, "outfit-01", "faithfulness", tmp_path/"output.json")


def test_replay_relevancy_trace_is_separate_and_opt_in(source, tmp_path, monkeypatch):
    monkeypatch.setenv("EVAL_OLLAMA_MODEL", "fixture-judge")
    monkeypatch.setenv("EVAL_EMBEDDING_MODEL", "fixture-embed")
    monkeypatch.setenv("EVAL_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(replay.runner, "evaluation_source_signature", lambda: "source")
    monkeypatch.setattr(replay, "provider_limits", lambda *a, **k: nullcontext())
    monkeypatch.setattr(replay.runner, "make_judges", lambda kind: (None, None, None, kind))
    def judge(row, *args, selected_metrics):
        assert row["capture_relevancy_trace"] is True
        assert selected_metrics == ["response_relevancy"]
        row["judge_scores"]["response_relevancy"] = 0.0
        row["relevancy_trace"] = {"noncommittal_flags": [1, 1, 1]}
    monkeypatch.setattr(replay.runner, "judge_one", judge)
    report = replay.replay(source, "outfit-01", "response_relevancy",
                           tmp_path/"trace.json", trace_relevancy=True)
    assert report["diagnostic_score"] == report["original_score"] == 0.0
    assert report["relevancy_trace"]["noncommittal_flags"] == [1, 1, 1]
    with pytest.raises(ValueError, match="requires response_relevancy"):
        replay.replay(source, "outfit-01", "faithfulness", tmp_path/"invalid.json",
                      trace_relevancy=True)
