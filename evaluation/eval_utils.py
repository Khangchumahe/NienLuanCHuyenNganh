"""Small evaluation helpers that do not import Ragas or LlamaIndex."""
import hashlib
import json
import math
import statistics
import time
from pathlib import Path


def select_samples(samples, count=None):
    rows = list(samples)
    if count is None or count >= len(rows):
        return rows
    if count <= 0:
        return []
    groups = {}
    for row in rows:
        groups.setdefault(row.get('group', ''), []).append(row)
    selected = []
    while len(selected) < count:
        advanced = False
        for group in groups.values():
            if group and len(selected) < count:
                selected.append(group.pop(0))
                advanced = True
        if not advanced:
            break
    return selected


def estimate_judge_work(samples, metrics, max_calls=None):
    logical = len(samples) * metrics
    bounded = min(logical, max_calls) if max_calls is not None else logical
    input_chars = sum(len(row.get('question', '')) + len(row.get('reference_answer', '')) + 600
                      for row in samples) * metrics
    return {
        'logical_judge_evaluations': logical,
        'bounded_evaluations': bounded,
        'estimated_input_tokens': (input_chars + 3) // 4,
        'estimated_output_tokens': bounded * 128,
        'estimation': 'Approximation at one request/metric/sample; metric internals may make multiple provider calls.',
    }


def judge_cache_key(question, response, contexts, model):
    raw = json.dumps([question, response, contexts, model], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def load_checkpoint(path):
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def write_checkpoint(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in records), encoding='utf-8')
    temporary.replace(path)


def is_resumable_completed(row):
    return row.get('judge_status') not in ('stopped_quota','stopped_call_budget','pending_budget',
                                          'pending','incomplete_metrics','error')


def throttle(rpm, sleeper=time.sleep):
    if rpm < 1:
        raise ValueError('rpm must be positive')
    sleeper(60.0 / rpm)


def summarize_scores(records):
    values = {}
    for row in records:
        scores = row.get('judge_scores')
        if not isinstance(scores, dict):
            continue
        for key, value in scores.items():
            if type(value) in (int, float) and math.isfinite(value):
                values.setdefault(key, []).append(float(value))
    return {
        key: {'N': len(scores), 'mean': statistics.mean(scores),
              'sample_stddev': statistics.stdev(scores) if len(scores) > 1 else None}
        for key, scores in values.items()
    }


def is_quota_stop(error):
    code = getattr(error, 'code', None) or getattr(error, 'status_code', None)
    status = str(getattr(error, 'status', '')).casefold()
    details = f'{error} {status} {type(error).__name__}'.casefold()
    try:
        code = int(code) if code is not None else None
    except (TypeError, ValueError):
        code = None
    return code == 429 or any(term in details for term in (
        'resource_exhausted', 'quota exceeded', 'daily limit', 'rate limit', 'too many requests',
    ))
