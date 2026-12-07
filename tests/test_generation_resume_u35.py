"""Preserve deliberate clarifications across evaluation sessions."""
from unittest.mock import Mock

from evaluation import run_generation_eval as runner
from evaluation.provider_budget import ProviderBudget


def test_resume_preserves_clarification_but_retries_failed_provider(tmp_path, monkeypatch):
    samples = [
        {"id": str(i), "group": "fixture", "question": f"Fixture {i}",
         "reference_answer": "Reference", "expected_behavior": "clarify" if i == 0 else "answer"}
        for i in range(3)
    ]
    clarification = {"answer": "Bạn đang nói tới mẫu nào ạ?", "rag_trace": {
        "generation_mode": "template", "gemini": {"status": "skipped_clarification"}}}
    failed = {"answer": "Provider fallback", "rag_trace": {
        "generation_mode": "template_fallback", "gemini": {"status": "error", "http_status": 503}}}
    llm = {"answer": "Gemini response", "rag_trace": {
        "generation_mode": "gemini_generated", "gemini": {"status": "called"}}}
    generate = Mock(side_effect=[clarification, failed, llm])
    monkeypatch.setattr(runner, "generate_answer", generate)
    monkeypatch.setattr(runner, "judge_one",
                        lambda row, *args: row.update(judge_scores=dict.fromkeys(runner.METRICS, 0.5)))
    kwargs = dict(mode="auto", judge="ollama", judge_model="fixture", golden_hash="fixture",
                  engine=None, judges=(None, None, None),
                  record_path=tmp_path/"checkpoint.jsonl", cache_path=tmp_path/"cache.json",
                  generation_signature="gen", judge_signature="judge",
                  judge_verified_templates=True, stop_on_gemini_quota=True)
    rows, stop = runner.collect_samples(samples, budget=ProviderBudget(None), **kwargs)
    assert stop is None and runner.is_completed_clarification(rows[0])
    assert not runner.is_completed_clarification(rows[1])
    assert rows[0]["judge_scores"] == {}
    generate = Mock(return_value=llm)
    monkeypatch.setattr(runner, "generate_answer", generate)
    resumed, stop = runner.collect_samples(samples, budget=ProviderBudget(None), resume=True, **kwargs)
    assert stop is None and generate.call_count == 1
    assert generate.call_args.args[1]["id"] == "1"
    assert resumed[0] == rows[0] and resumed[2] == rows[2]
    assert resumed[1]["answer_source"] == "llm"
    assert runner.evaluation_coverage(samples, resumed, "auto", "ollama", True)["all"]["generated_not_eligible_N"] == 1


def test_clarification_is_not_completed_when_provider_attempted_or_record_incomplete():
    row = dict(generation_done=True, answer_source="rules_fallback",
               gemini_status="skipped_clarification", llm_attempted=False, llm_failed=False,
               judge_status="skipped_rules_fallback", judge_scores={}, error=False, response="Clarify")
    assert runner.is_completed_clarification(row)
    for field, value in [("llm_attempted", True), ("llm_failed", True), ("generation_done", False),
                         ("judge_status", "pending"), ("error", True), ("response", ""),
                         ("judge_scores", {"faithfulness": 1}), ("gemini_status", "error")]:
        assert not runner.is_completed_clarification({**row, field: value})
