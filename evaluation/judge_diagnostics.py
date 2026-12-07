"""Opt-in observation of the RAGAS relevancy metric, without changing its score."""
import math


def trace_relevancy(metric_class, trace):
    """Observe the existing hooks. Do not add model or embedding requests.

    This is a diagnostic adapter to the pinned RAGAS API, not a new metric.
    The superclass remains responsible for the entire scoring calculation.
    """
    if not all(callable(getattr(metric_class, name, None))
               for name in ("_calculate_score", "calculate_similarity")):
        raise ValueError("Installed ResponseRelevancy lacks diagnostic hooks.")

    class TracedResponseRelevancy(metric_class):
        def _calculate_score(self, answers, row):
            trace["generated_questions"] = [str(item.question) for item in answers]
            trace["noncommittal_flags"] = [int(item.noncommittal) for item in answers]
            trace["all_noncommittal"] = bool(answers) and all(trace["noncommittal_flags"])
            value = super()._calculate_score(answers, row)
            trace["returned_score"] = float(value) if math.isfinite(float(value)) else None
            return value

        def calculate_similarity(self, question, generated_questions):
            values = super().calculate_similarity(question, generated_questions)
            trace["cosine_similarities"] = [
                float(value) if math.isfinite(float(value)) else None for value in values
            ]
            valid = trace["cosine_similarities"]
            trace["cosine_mean"] = (sum(valid) / len(valid)
                                    if valid and all(value is not None for value in valid) else None)
            return values

    return TracedResponseRelevancy
