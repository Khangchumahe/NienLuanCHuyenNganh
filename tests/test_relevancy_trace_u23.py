from types import SimpleNamespace

import pytest

from evaluation.judge_diagnostics import trace_relevancy


class FakeMetric:
    def __init__(self):
        self.calls = 0

    def calculate_similarity(self, question, generated_questions):
        self.calls += 1
        return [0.8, 0.6]

    def _calculate_score(self, answers, row):
        values = self.calculate_similarity(row["user_input"], [answer.question for answer in answers])
        return sum(values) / len(values) * int(not all(answer.noncommittal for answer in answers))


@pytest.mark.parametrize("flags,expected", [([1, 1], 0.0), ([0, 1], 0.7)])
def test_observer_preserves_underlying_metric_and_does_not_add_calls(flags, expected):
    trace = {}
    metric = trace_relevancy(FakeMetric, trace)()
    answers = [SimpleNamespace(question="Question " + str(i), noncommittal=flag)
               for i, flag in enumerate(flags)]
    assert metric._calculate_score(answers, {"user_input": "Original"}) == pytest.approx(expected)
    assert metric.calls == 1
    assert trace["generated_questions"] == ["Question 0", "Question 1"]
    assert trace["noncommittal_flags"] == flags
    assert trace["all_noncommittal"] == all(flags)
    assert trace["cosine_similarities"] == [0.8, 0.6]
    assert trace["cosine_mean"] == pytest.approx(0.7)
    assert trace["returned_score"] == pytest.approx(expected)


def test_observer_fails_clearly_when_pinned_hooks_are_absent():
    with pytest.raises(ValueError, match="diagnostic hooks"):
        trace_relevancy(object, {})


def test_observer_keeps_nonfinite_diagnostics_json_safe():
    class NonfiniteMetric(FakeMetric):
        def calculate_similarity(self, question, generated_questions):
            return [float("nan"), 0.6]

    trace = {}
    metric = trace_relevancy(NonfiniteMetric, trace)()
    answers = [SimpleNamespace(question="Question", noncommittal=0)]
    metric._calculate_score(answers, {"user_input": "Original"})
    assert trace["cosine_similarities"] == [None, 0.6]
    assert trace["cosine_mean"] is None and trace["returned_score"] is None
