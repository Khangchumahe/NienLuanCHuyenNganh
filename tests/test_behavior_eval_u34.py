from evaluation.run_behavior_eval import run_checks, summarize


def test_synthetic_behavior_ownership_regression():
    records = run_checks()
    report = summarize(records)
    assert report["N"] == 16
    assert report["passed"] == 16, [row for row in records if not row["passed"]]
    assert report["by_surface"]["sqlite_tool"] == {"N": 4, "passed": 4}
    assert report["by_surface"]["agentic_fulfillment_mock_intent"] == {"N": 4, "passed": 4}


def test_harness_detects_unauthorized_tool_payload(monkeypatch):
    from services import agentic_tools
    real = agentic_tools.db_lookup_order_for_customer

    def unsafe(code, uid):
        result = real(code, uid)
        if uid is not None and not result["found"]:
            result["customer_address"] = "Fixture Address Canary"
        return result

    monkeypatch.setattr(agentic_tools, "db_lookup_order_for_customer", unsafe)
    records = run_checks()
    failures = {(row["case"], row["surface"]) for row in records if not row["passed"]}
    assert ("non_owner", "sqlite_tool") in failures
    assert ("non_owner", "agentic_fulfillment_mock_intent") in failures
    assert ("missing", "sqlite_tool") in failures
    assert summarize(records)["passed"] < 16


def test_report_does_not_count_failed_check_as_pass():
    summary = summarize([{"surface": "fixture", "passed": True},
                         {"surface": "fixture", "passed": False}])
    assert summary == {"N": 2, "passed": 1, "by_surface": {"fixture": {"N": 2, "passed": 1}}}
