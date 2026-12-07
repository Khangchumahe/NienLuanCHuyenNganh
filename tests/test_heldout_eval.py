import json
import pytest

from evaluation.run_heldout_eval import ROOT, normalize_question, validate_heldout, source_hash


def candidate(**overrides):
    return json.dumps({'id':'unit-row','question':'__unit_fixture__','author':'unit-test',
                       'labels':{},'expected_action':'clarify',**overrides})


def test_valid_heldout_payload_keeps_authored_behavior():
    assert validate_heldout(candidate(),[])[0]['expected_action']=='clarify'


@pytest.mark.parametrize(('payload','reference','error'),[
    (candidate(author=' '), [], 'thiếu author'),
    (candidate(question='Áo Nam?'), [[{'question':'ao nam!'}]], 'trùng'),
    (candidate()+'\n'+candidate(id='second'), [], 'trùng'),
    (candidate(expected_action='guess'), [], 'expected_action'),
    (candidate(expected_action='answer'), [], 'labels'),
    (candidate(labels={'budget':500000}), [], 'budget_mode'),
    ((ROOT/'evaluation/data/heldout_TEMPLATE.jsonl').read_text(encoding='utf-8'), [], 'ví dụ'),
])
def test_heldout_rejects_invalid_and_development_questions(payload, reference, error):
    with pytest.raises(ValueError,match=error):
        validate_heldout(payload,reference)


def test_heldout_source_hash_changes_with_code_and_skips_db(tmp_path):
    package=tmp_path/'database'
    package.mkdir()
    file=package/'schema.sql'
    file.write_text('select 1',encoding='utf-8')
    initial=source_hash(tmp_path,'database')
    (package/'fixture.sqlite').write_bytes(b'non-source')
    assert source_hash(tmp_path,'database')==initial
    file.write_text('select 2',encoding='utf-8')
    assert source_hash(tmp_path,'database')!=initial


def test_v4_preserves_v3_and_has_balanced_clarification_additions():
    data=ROOT/'evaluation/data'
    v3=[json.loads(line) for line in (data/'retrieval_set_v3.jsonl').read_text(encoding='utf-8').splitlines()]
    v4=[json.loads(line) for line in (data/'retrieval_set_v4.jsonl').read_text(encoding='utf-8').splitlines()]
    assert v4[:len(v3)]==v3
    added=v4[len(v3):]
    assert sum(r['expected_action']=='clarify' for r in added)==20
    assert sum(r['expected_action']=='answer' for r in added)==20
    assert all(r['author']=='Codex' and r['reviewed_by'] is None for r in added)
    normalized={normalize_question(r['question']) for r in v3}
    assert not normalized.intersection(normalize_question(r['question']) for r in added)


def test_heldout_cli_passes_provenance_and_requires_sql_reference_derivation(tmp_path,monkeypatch,capsys):
    import hashlib
    import sys
    from evaluation import run_heldout_eval

    fixture=tmp_path/'unit.jsonl'
    fixture.write_text(candidate(),encoding='utf-8')
    captured={}
    monkeypatch.setattr(run_heldout_eval,'evaluate_retrieval',lambda rows,path,**kwargs:captured.update(kwargs))
    monkeypatch.setattr(run_heldout_eval,'RUNLOG',tmp_path/'runlog.jsonl')
    monkeypatch.setattr(sys,'argv',['run_heldout_eval.py','--confirm-frozen',str(fixture)])
    run_heldout_eval.main()
    assert captured['derive_references'] is True
    assert captured['extra_metadata']['golden_set_sha256']==hashlib.sha256(fixture.read_bytes()).hexdigest()
    assert set(captured['extra_metadata']['source_sha256'])=={'services','database'}
    assert 'mất giá trị độc lập' in capsys.readouterr().err
