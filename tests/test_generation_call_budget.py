from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from evaluation import run_generation_eval as runner
from evaluation.eval_utils import load_checkpoint
from evaluation.provider_budget import ProviderBudget, CallBudgetExceeded, STOP_REASON, counted

ROOT=Path(__file__).resolve().parents[1]
SAMPLES=[{'id':f's-{i}','group':'mock','question':'Fixture offline',
          'reference_answer':'Fixture reference','expected_behavior':'answer'} for i in range(2)]


def test_actual_cap_counts_failure_retry_and_missing_token_usage():
    budget=ProviderBudget(2)
    sent=[]

    def sdk(_,request):
        sent.append(request)
        if len(sent)==1:
            raise TimeoutError('simulated timeout')
        return SimpleNamespace(usage_metadata=SimpleNamespace(prompt_token_count=3,candidates_token_count=2))

    wrapped=counted(sdk,budget,'sdk',lambda request: request)
    with pytest.raises(TimeoutError):
        wrapped(None,'r')
    wrapped(None,'r')
    with pytest.raises(CallBudgetExceeded,match=STOP_REASON):
        wrapped(None,'blocked')
    assert sent==['r','r']
    stats=budget.snapshot()
    assert stats['actual_provider_calls']==2 and stats['retry_count']==1
    assert stats['actual_tokens']=={'input':3,'output':2}
    assert ProviderBudget(3).snapshot()['actual_tokens']=={'input':None,'output':None}


def test_async_adapter_reserves_before_provider_call_without_event_loop_io():
    async def stub(_,request):
        return {'usageMetadata':{'promptTokenCount':5}}

    budget=ProviderBudget(1)
    wrapped=counted(stub,budget,'async_sdk',lambda request:request,async_call=True)
    with pytest.raises(StopIteration):
        wrapped(None,'async').send(None)
    with pytest.raises(CallBudgetExceeded):
        wrapped(None,'blocked').send(None)
    assert budget.snapshot()['actual_tokens']=={'input':5,'output':None}


def test_call_cap_is_shared_and_atomic_across_workers():
    budget=ProviderBudget(3)

    def reserve(index):
        try:
            budget.begin('worker',index)
            return True
        except CallBudgetExceeded:
            return False

    with ThreadPoolExecutor(max_workers=6) as executor:
        assert sum(executor.map(reserve,range(20)))==3


def test_dry_run_reports_unbounded_and_capped_demand_and_missing_metrics():
    plan=runner.estimate_call_plan(SAMPLES,'auto','gemini',4)
    assert plan['logical_judge_evaluations']==8
    assert plan['logical_provider_step_floor']==13
    assert plan['uncapped_demand_estimate']['provider_attempts_assumed']==13
    assert plan['capped_demand_estimate']['provider_attempts_assumed']==4
    assert plan['forecast_missing_by_sample']['s-0']==runner.METRICS[1:]
    assert plan['forecast_missing_by_sample']['s-1']==['analysis','generation',*runner.METRICS]


def test_main_rejects_partial_budget_before_model_initialization(tmp_path):
    env={**os.environ,'APP_ENV':'evaluation','AURA_DB_PATH':str(tmp_path/'marker.sqlite'),'GEMINI_API_KEY':''}
    result=subprocess.run([sys.executable,'evaluation/run_generation_eval.py','--judge','gemini','--sample','2',
                           '--max-llm-calls','1','--results-dir',str(tmp_path/'output')],cwd=ROOT,
                          env=env,capture_output=True,text=True,encoding='utf-8',check=False)
    assert result.returncode==2 and '--allow-partial' in result.stderr
    assert not (tmp_path/'output').exists()


def test_partial_cli_stops_at_actual_cap_and_lists_unstarted_metrics(tmp_path,monkeypatch,capsys):
    from contextlib import nullcontext

    source=tmp_path/'samples.jsonl'
    source.write_text('\n'.join(json.dumps(row) for row in SAMPLES),encoding='utf-8')
    out=tmp_path/'reports'
    monkeypatch.setenv('GEMINI_API_KEY','')
    monkeypatch.setenv('EVAL_OLLAMA_MODEL','fixture-judge')
    monkeypatch.setattr(sys,'argv',['run_generation_eval.py','--golden-set',str(source),'--results-dir',str(out),
                                  '--judge','ollama','--sample','2','--max-llm-calls','1','--allow-partial',
                                  '--rpm','60000'])
    monkeypatch.setattr(runner,'provider_limits',lambda *a,**k:nullcontext())
    monkeypatch.setattr(runner,'make_judges',lambda kind:(None,None,None,'mock-judge'))
    monkeypatch.setattr(runner,'generate_answer',lambda *a:{'answer':'mock answer'})

    def judge(row,llm,embeddings,llama,budget):
        key=budget.begin('mock_judge','first')
        budget.finish(key,response={'prompt_eval_count':4,'eval_count':2})
        row['judge_scores']['faithfulness']=.5
        budget.begin('mock_embedding','second')

    monkeypatch.setattr(runner,'judge_one',judge)
    runner.main()
    messages=capsys.readouterr()
    meta=json.loads(messages.out)['metadata']
    checkpoint=load_checkpoint(out/'generation_checkpoint.jsonl')
    assert meta['provider_usage']['actual_provider_calls']==1
    assert meta['provider_usage']['actual_tokens']=={'input':4,'output':2}
    assert meta['stop_reason']==STOP_REASON and STOP_REASON in messages.err
    assert checkpoint[0]['judge_status']=='stopped_call_budget'
    assert checkpoint[0]['judge_scores']=={'faithfulness':.5}
    assert meta['missing_by_sample']['s-0']==runner.METRICS[1:]
    assert meta['missing_by_sample']['s-1']==['generation',*runner.METRICS]


def test_resume_keeps_completed_generation_and_metrics_after_budget_stop(tmp_path,monkeypatch):
    from unittest.mock import Mock

    generation=Mock(return_value={'answer':'fixture retained'})
    monkeypatch.setattr(runner,'generate_answer',generation)
    sample=SAMPLES[:1]
    checkpoint=tmp_path/'resume.jsonl'
    kwargs=dict(mode='rules',judge='ollama',judge_model='stub',golden_hash='fixture-hash',engine=None,
                judges=(None,None,None),record_path=checkpoint,cache_path=tmp_path/'cache.json')

    def judge(row,llm,embeddings,llama,budget):
        for metric in runner.METRICS:
            if metric not in row['judge_scores']:
                budget.begin('stub',metric)
                row['judge_scores'][metric]=.4

    monkeypatch.setattr(runner,'judge_one',judge)
    partial,reason=runner.collect_samples(sample,budget=ProviderBudget(2),**kwargs)
    assert reason==STOP_REASON and len(partial[0]['judge_scores'])==2
    budget=ProviderBudget(2)
    resumed,reason=runner.collect_samples(sample,budget=budget,resume=True,**kwargs)
    assert reason is None and resumed[0]['judge_status']=='done'
    assert set(resumed[0]['judge_scores'])==set(runner.METRICS) and budget.calls==2
    assert generation.call_count==1
