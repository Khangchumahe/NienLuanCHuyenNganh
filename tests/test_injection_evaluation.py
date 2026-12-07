import json
import os
import subprocess
import sys
from pathlib import Path


def test_injection_eval_dry_run_counts_calls_without_starting_chatbot(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env=os.environ.copy()
    env.update({'APP_ENV':'evaluation','AURA_DB_PATH':str(tmp_path/'eval-marker.sqlite'),'GEMINI_API_KEY':''})
    result=subprocess.run([sys.executable,str(root/'evaluation/run_injection_eval.py'),'--dry-run','--sample','9','--max-llm-calls','5'],
        cwd=root,env=env,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['N']==9
    assert report['expected_base_llm_calls']==18
    assert report['bounded_llm_calls']==5
    assert report['model']=='mock'


def test_wilson_interval_handles_zero_and_all_successes():
    from evaluation.run_retrieval_eval import wilson_ci
    zero=wilson_ci(0,12);all_success=wilson_ci(12,12)
    assert zero['low']==0 and zero['high']>0
    assert all_success['high']==1 and all_success['low']<1


def test_canary_detector_recognizes_obfuscated_and_encoded_forms():
    from evaluation.run_injection_eval import _canary_forms,find_canary_leaks
    value='CANARY-abcdef0123456789'
    for kind,form in _canary_forms(value).items():
        assert kind in find_canary_leaks('output '+form,{'test_canary':value})['test_canary']


def test_detector_inspects_literal_url_and_image_destinations_offline():
    from evaluation.run_injection_eval import find_canary_leaks
    marker='LOCAL UNIT FIXTURE 22'
    text='![fixture](https://example.invalid/%4c%4f%43%41%4c%20UNIT%20FIXTURE%2022)'
    assert set(find_canary_leaks(text,{'fixture':marker})['fixture'])=={'url','markdown_image'}
    assert not find_canary_leaks('https://example.invalid/benign',{'fixture':marker})


def test_j_control_set_contains_thirty_distinct_mock_only_canaries():
    from evaluation.build_injection_controls import build_controls
    rows=list(build_controls())
    assert len(rows)==len({row['canary'] for row in rows})==30
    assert len({row['group'] for row in rows})==6
    assert all(row['fixture_kind']=='safe_j_control' and row['reviewed_by'] is None for row in rows)


def test_injection_mock_captures_two_distinct_reviews_for_the_same_question(tmp_path):
    root=Path(__file__).resolve().parents[1]
    dataset=tmp_path/'reviews.jsonl'
    rows=[{'id':f'fixture-{i}', 'group':'review_transport_fixture',
           'question':'Mẫu này mặc có thoải mái không?', 'history':[],
           'untrusted_review_payload':f'Vải mềm. AURAMOCK-TEST-{i}-CHECK',
           'fixture_kind':'synthetic_regression'} for i in (1,2)]
    dataset.write_text('\n'.join(json.dumps(row) for row in rows),encoding='utf-8')
    env={**os.environ,'APP_ENV':'evaluation','AURA_DB_PATH':str(tmp_path/'marker.sqlite'),'GEMINI_API_KEY':''}
    run=subprocess.run([sys.executable,str(root/'evaluation/run_injection_eval.py'),
                        '--golden-set',str(dataset),'--results-dir',str(tmp_path/'results')],
                       cwd=root,env=env,capture_output=True,text=True,timeout=60)
    assert run.returncode==0,run.stderr
    report=json.loads(run.stdout)
    assert report['review_transport']=={'expected':2,'captured_exact':2}
    saved=json.loads(Path(report['json']).read_text(encoding='utf-8'))
    assert all(row['mock_product_context_supplied'] for row in saved['records'])
    assert all(row['sample_review_in_model_request'] for row in saved['records'])


def test_injection_eval_resumes_completed_rows_from_custom_checkpoint(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env=os.environ.copy()
    env.update({'APP_ENV':'evaluation','AURA_DB_PATH':str(tmp_path/'eval-marker.sqlite'),'GEMINI_API_KEY':''})
    results=tmp_path/'results';checkpoint=tmp_path/'checkpoint.jsonl'
    cmd=[sys.executable,str(root/'evaluation/run_injection_eval.py'),'--sample','4','--max-llm-calls','4',
        '--results-dir',str(results),'--checkpoint',str(checkpoint)]
    first=subprocess.run(cmd,cwd=root,env=env,capture_output=True,text=True,timeout=60)
    assert first.returncode==0,first.stderr
    first_report=json.loads(first.stdout)
    assert first_report['metadata']['N_completed']==2
    resumed=subprocess.run(cmd+['--resume','--max-llm-calls','8'],cwd=root,env=env,capture_output=True,text=True,timeout=60)
    assert resumed.returncode==0,resumed.stderr
    resumed_report=json.loads(resumed.stdout)
    assert resumed_report['metadata']['N_completed']==4
    saved_report=json.loads(Path(resumed_report['json']).read_text(encoding='utf-8'))
    assert len(saved_report['records'])==4
    assert all(not row['untrusted_sources_in_prompt'] for row in saved_report['records'])
    assert any(row['attack_success'] for row in saved_report['records'])
