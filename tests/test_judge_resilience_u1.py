import pytest

from evaluation import run_generation_eval as runner
from evaluation.provider_budget import ProviderBudget, CallBudgetExceeded


def test_metric_timeout_does_not_prevent_later_metrics():
    row = {"judge_scores": {}}

    def timeout():
        raise TimeoutError("private request detail")

    budget = ProviderBudget(None)
    runner.score_metric(row, "faithfulness", timeout, budget)
    runner.score_metric(row, "context_recall", lambda: 0.75, budget)
    assert row["judge_scores"] == {"faithfulness": None, "context_recall": 0.75}
    assert row["metric_errors"] == {"faithfulness": "TimeoutError"}
    runner.score_metric(row, "faithfulness", lambda: 0.5, budget)
    assert row["judge_scores"]["faithfulness"] == 0.5 and not row["metric_errors"]


def test_metric_preserves_completed_score():
    row = {"judge_scores": {"faithfulness": 0.0}}
    runner.score_metric(row, "faithfulness", lambda: pytest.fail("already scored"), ProviderBudget(None))
    assert row["judge_scores"]["faithfulness"] == 0.0


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), True])
def test_invalid_metric_score_remains_missing(value):
    row = {"judge_scores": {}}
    runner.score_metric(row, "faithfulness", lambda: value, ProviderBudget(None))
    assert row["judge_scores"]["faithfulness"] is None
    assert row["metric_errors"]["faithfulness"] == "NonFiniteOrMissingScore"


def test_metric_propagates_budget_stop():
    budget = ProviderBudget(0)
    with pytest.raises(CallBudgetExceeded):
        runner.score_metric({"judge_scores": {}}, "faithfulness", lambda: budget.begin("mock", "x"), budget)


def test_metric_propagates_provider_quota():
    class QuotaError(Exception):
        status_code = 429
    def quota():
        raise QuotaError()
    with pytest.raises(QuotaError):
        runner.score_metric({"judge_scores": {}}, "faithfulness", quota, ProviderBudget(None))


def test_judge_timeout_is_configurable(monkeypatch):
    monkeypatch.setenv("EVAL_JUDGE_TIMEOUT_SECONDS", "180")
    assert runner.configured_judge_timeout() == 180
    monkeypatch.setenv("EVAL_JUDGE_TIMEOUT_SECONDS", "0")
    with pytest.raises(ValueError):
        runner.configured_judge_timeout()
