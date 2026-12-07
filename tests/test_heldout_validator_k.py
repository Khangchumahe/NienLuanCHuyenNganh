import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from evaluation.heldout_validation import tokens, validate_file
from evaluation.run_heldout_eval import ROOT, RERUN_LABEL, normalize_question, reserve_run, validate_heldout
from evaluation.seed_catalog_view import temporary_seed_catalog


def sample(id_, question, action='answer', labels=None, author='Nguyễn Mai', **extra):
    return {'id':id_,'question':question,'expected_action':action,'labels':labels or {},'author':author,**extra}


GOOD = [
    sample('a','Fixture K: sơ mi nam Oxford trắng',labels={'category':'sơ mi nam','subtype':'so_mi','color':'trắng'}),
    sample('b','Fixture K: món đằng kia là gì?',action='clarify',author='Trần Nam'),
    sample('c','Fixture K: muốn quần nam size 6XL',action='no_match',labels={'category':'quần nam','size':'6XL'},author='Hà An'),
]


@pytest.fixture(scope='module')
def catalog():
    with temporary_seed_catalog() as conn:
        yield conn


def report(catalog, rows, dev=()):
    content='\n'.join(json.dumps(row,ensure_ascii=False) for row in rows)
    return validate_file(content,dev,catalog,validate_heldout,normalize_question)[1]


@pytest.mark.parametrize('index',range(3))
def test_validator_three_valid_fixtures_have_sql_ground_truth(catalog,index):
    result=report(catalog,GOOD)
    assert not result['blocking_errors'] and result['summary']['N']==3
    row=result['samples'][index]
    assert 'label_keys' in row and not row['blocking_errors']
    if index==0:
        assert row['R']>0
    if index==2:
        assert row['R']==0 and 'Size không có' in row['info'][0]


@pytest.mark.parametrize('labels,error',[
    ({'category':'áo','extra':1},'ngoài schema'),
    ({'category':'áo','budget':300000},'budget_mode'),
    ({'category':'áo','subtype':'does_not_exist'},'subtype'),
])
def test_validator_three_schema_errors(catalog,labels,error):
    data=report(catalog,[sample('schema','Fixture mẫu schema',labels=labels)])
    assert any(error in err for err in data['blocking_errors'])


@pytest.mark.parametrize('labels,action,fragment',[
    ({'category':'áo','size':'6XL'},'answer','R=0'),
    ({'category':'áo'},'no_match','R>0'),
    ({'size':'M'},'answer','quy tắc 7'),
])
def test_validator_three_catalog_inconsistencies(catalog,labels,action,fragment):
    data=report(catalog,[sample('catalog','Fixture so nhãn catalog',action=action,labels=labels)])
    assert not data['blocking_errors']
    assert any(fragment in msg for msg in data['samples'][0]['warnings'])


@pytest.mark.parametrize('author',['','member_17','Codex Bot'])
def test_validator_three_author_cases(catalog,author):
    data=report(catalog,[sample('person','Fixture kiểm tra author',labels={'category':'áo'},author=author)])
    assert 'Author rỗng' in data['samples'][0]['warnings'][0]
    assert bool(data['blocking_errors']) is (not author)


@pytest.mark.parametrize('signal',['jaccard','signature','base'])
def test_validator_three_overlap_signals(catalog,signal):
    labels={'category':'áo','budget':300000,'budget_mode':'cap'}
    row=sample('new','Shop áo trắng 3 xị nha',labels=labels)
    dev=sample('dev','Áo trắng 300k nhé',labels={'category':'áo nữ'})
    if signal=='signature':
        dev=sample('dev','Đồ thời trang mặc mùa hè màu đen',labels=labels)
    elif signal=='base':
        row=sample('new','Fixture phối món cho buổi gặp',labels={'base_product_id':1,'complement_categories':['quần']},group='outfit')
        dev=sample('dev','Fixture về món phối khác',labels={'base_product_id':1,'complement_categories':['đầm & váy']},group='outfit')
    data=report(catalog,[row],[('fixture-dev.jsonl',[dev])])
    assert data['pairs'] and not data['blocking_errors']
    pair=data['pairs'][0]
    assert {'jaccard':pair['jaccard']>=.6,'signature':pair['same_signature'],'base':pair['same_base_product']}[signal]


@pytest.mark.parametrize('signal',['stock','ids','distribution'])
def test_validator_three_other_warnings(catalog,signal):
    row=sample('warning','Mẫu áo còn hàng không?',action='no_match',labels={'category':'áo','in_stock':False},
               action_reason='relevant_ids: [9998, 9999]')
    data=report(catalog,[row])
    fields={'stock':data['samples'][0]['warnings'],'ids':data['samples'][0]['warnings'],'distribution':data['warnings']}
    fragment={'stock':'trạng thái tồn kho','ids':'ID viết tay','distribution':'dưới 60'}[signal]
    assert any(fragment in msg for msg in fields[signal])
    assert data['summary']['accent_ratios']['with_accents']==1


@pytest.mark.parametrize('question',['Áo này còn hàng không?','Mẫu này đã hết hàng à?','Kiểm tra tồn kho mẫu áo.'])
def test_three_status_queries_warn_if_labeled_no_match(catalog,question):
    row=sample('stock',question,action='no_match',labels={'category':'áo','stock_min':0,'stock_max':0})
    data=report(catalog,[row])
    assert any('trạng thái tồn kho' in warning for warning in data['samples'][0]['warnings'])


@pytest.mark.parametrize('signal,fragment',[
    ('single_group','Group'),('same_author','hơn 60%'),('no_accents','hơn 85%'),
])
def test_three_distribution_thresholds(catalog,signal,fragment):
    rows=[sample(f'dist-{i}',f'Mau gia {i}' if signal=='no_accents' else f'Mẫu giả {i}',
                 action='clarify',author='Hà An' if signal=='same_author' else f'Nhóm {i}',
                 group='small' if signal=='single_group' else 'review') for i in range(3)]
    assert any(fragment in warning for warning in report(catalog,rows)['warnings'])


def test_validate_only_never_scores_or_opens_runlog(tmp_path,monkeypatch,capsys):
    from evaluation import run_heldout_eval as cli
    fixture=tmp_path/'sample.jsonl'
    fixture.write_text('\n'.join(json.dumps(row,ensure_ascii=False) for row in GOOD),encoding='utf-8')
    monkeypatch.setattr(cli,'evaluate_retrieval',lambda *a,**k:pytest.fail('validator ran scorer'))
    monkeypatch.setattr(cli,'RUNLOG',tmp_path/'runlog.jsonl')
    monkeypatch.setattr(sys,'argv',['run_heldout_eval.py','--validate-only',str(fixture)])
    assert cli.main()==0
    out=capsys.readouterr().out
    assert out.splitlines()[-1]=='VALIDATOR: PASS' and 'system_ranked_ids' not in out
    assert not cli.RUNLOG.exists()


def test_runlog_is_append_only_and_requires_a_rerun_reason(tmp_path):
    path=tmp_path/'runs.jsonl'
    first=reserve_run(path,{'golden_set_sha256':'x','git_commit':'commit-a'})
    prefix=path.read_bytes()
    assert first['run_label']=='FROZEN'
    with pytest.raises(ValueError,match='rerun-reason'):
        reserve_run(path,{'golden_set_sha256':'x'})
    assert path.read_bytes()==prefix
    second=reserve_run(path,{'golden_set_sha256':'x'},'fixture audit')
    assert path.read_bytes().startswith(prefix)
    assert second['run_label']==RERUN_LABEL and second['rerun_reason']=='fixture audit'


def test_freeze_flag_required_before_any_catalog_or_scoring(tmp_path):
    env={**os.environ,'AURA_DB_PATH':str(tmp_path/'marker.sqlite'),'PYTHONIOENCODING':'utf-8'}
    result=subprocess.run([sys.executable,'evaluation/run_heldout_eval.py',str(tmp_path/'does-not-exist.jsonl')],
                          cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',check=False)
    assert result.returncode==2 and '--confirm-frozen' in result.stderr


@pytest.mark.parametrize('marker',[None,ROOT/'database/store.db'])
def test_dump_requires_safe_explicit_db(marker):
    env={**os.environ,'PYTHONIOENCODING':'utf-8'}
    env.pop('AURA_DB_PATH',None)
    if marker is not None:
        env['AURA_DB_PATH']=str(marker)
    out=subprocess.run([sys.executable,'evaluation/dump_seed_catalog.py'],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',check=False)
    assert out.returncode!=0 and 'Từ chối' in out.stderr


def test_dump_stdout_and_csv_use_temporary_catalog(tmp_path):
    env={**os.environ,'AURA_DB_PATH':str(tmp_path/'marker.sqlite'),'PYTHONIOENCODING':'utf-8',
         'TEMP':str(tmp_path),'TMP':str(tmp_path),'TMPDIR':str(tmp_path)}
    result=subprocess.run([sys.executable,'evaluation/dump_seed_catalog.py'],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',check=True)
    last=result.stdout.splitlines()[-1]
    assert last.startswith('CSV: ')
    path=Path(last[5:])
    assert path.parent==tmp_path
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    assert rows and 'sizes_stock' in rows[0] and not (tmp_path/'marker.sqlite').exists()


def test_currency_tokens_normalize_slang_and_fillers():
    assert tokens('Shop áo dưới 3 xị nhé')==tokens('Ao duoi 300k ko')
    assert tokens('Áo 1,2 củ')==tokens('Áo 1.200.000 ạ')
