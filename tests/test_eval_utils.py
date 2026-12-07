from evaluation.eval_utils import (
    estimate_judge_work, is_quota_stop, is_resumable_completed, judge_cache_key,
    load_checkpoint, select_samples, summarize_scores, throttle, write_checkpoint,
)
import json
import os
import subprocess
import sys
from pathlib import Path


def test_cache_key_is_stable_and_changes_with_model():
    key = judge_cache_key('q', 'a', ['ctx'], 'model-a')
    assert key == judge_cache_key('q', 'a', ['ctx'], 'model-a')
    assert key != judge_cache_key('q', 'a', ['ctx'], 'model-b')


def test_checkpoint_write_load_and_resume_discards_only_incomplete_quota_rows(tmp_path):
    path = tmp_path / 'checkpoint.jsonl'
    rows = [{'id': 'done', 'judge_status': 'done'}, {'id': 'stop', 'judge_status': 'stopped_quota'}]
    write_checkpoint(path, rows)
    loaded = load_checkpoint(path)
    assert loaded == rows
    assert [row['id'] for row in loaded if is_resumable_completed(row)] == ['done']
    assert not is_resumable_completed({'judge_status': 'pending_budget'})


def test_sample_selection_is_stratified_and_deterministic():
    rows = [{'id': f'{group}-{i}', 'group': group} for group in ('a', 'b', 'c') for i in range(4)]
    selected = select_samples(rows, 5)
    assert selected == select_samples(rows, 5)
    assert [row['group'] for row in selected] == ['a', 'b', 'c', 'a', 'b']


def test_dry_run_estimate_and_score_aggregation():
    work = estimate_judge_work([{'question': 'q', 'reference_answer': 'r'}] * 3, 4, 5)
    assert work['logical_judge_evaluations'] == 12
    assert work['bounded_evaluations'] == 5
    summary = summarize_scores([{'judge_scores': {'faithfulness': 0.2}},
                                {'judge_scores': {'faithfulness': 0.8}}])
    assert summary['faithfulness']['N'] == 2
    assert summary['faithfulness']['mean'] == 0.5
    assert summary['faithfulness']['sample_stddev'] > 0


def test_throttle_uses_injected_sleep_and_quota_detector_handles_429():
    slept = []
    throttle(4, sleeper=slept.append)
    assert slept == [15.0]
    class RateLimitError(Exception):
        status_code = 429
    assert is_quota_stop(RateLimitError('rate limited'))
    assert not is_quota_stop(ValueError('bad input'))


def test_generation_eval_dry_run_reports_stratified_sample_without_judge(tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env.update({'APP_ENV': 'evaluation', 'AURA_DB_PATH': str(tmp_path / 'eval-marker.sqlite'),
                'GEMINI_API_KEY': ''})
    result = subprocess.run(
        [sys.executable, str(root / 'evaluation/run_generation_eval.py'),
         '--dry-run', '--judge', 'gemini', '--sample', '7', '--max-llm-calls', '9'],
        cwd=root, env=env, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report['samples'] == 7
    assert report['logical_judge_evaluations'] == 28
    assert report['bounded_evaluations'] == 9
    assert report['judge'] == 'gemini'
