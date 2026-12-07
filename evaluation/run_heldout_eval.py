"""Score only team-authored, previously unseen retrieval questions."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.run_retrieval_eval import evaluate_retrieval
from evaluation.safety import require_explicit_temp_db
from evaluation.heldout_validation import validate_file
from evaluation.seed_catalog_view import temporary_seed_catalog

WARNING = 'Cảnh báo: sửa quy tắc sau khi xem kết quả làm tập này mất giá trị độc lập.'
TEMPLATE_MARKER = 'VÍ DỤ, XÓA TRƯỚC KHI DÙNG'
ACTIONS = {'answer', 'clarify', 'no_match', 'undecided'}
LABEL_FIELDS = {'category','subtype','budget','budget_mode','color','size','material','style',
                'exact_material','soft_intent','in_stock','stock_min','stock_max',
                'base_product_id','base_product','complement_categories'}
CATEGORIES = {'áo','áo nam','áo nữ','sơ mi','sơ mi nam','sơ mi nữ',
              'quần','quần nam','quần nữ','áo khoác','đầm & váy'}
RUNLOG = ROOT/'evaluation/results/heldout_RUNLOG.jsonl'
RERUN_LABEL = 'RERUN, không còn độc lập'
# These historical sets were already exposed to development/review. A renamed
# or reordered copy is not a new independent evaluation cohort.
EXPOSED_DATASETS = ('heldout_set_v1', 'heldout_new_42', 'heldout_final')


def normalize_question(question):
    folded = unicodedata.normalize('NFKD', question.casefold()).replace('đ', 'd')
    return ''.join(char for char in folded if char.isalnum())


def validate_heldout(content, development_sets):
    development = {normalize_question(row['question']) for dataset in development_sets for row in dataset}
    questions, ids, rows = set(), set(), []
    for line_no, line in enumerate(content.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f'Dòng {line_no}: JSON không hợp lệ.') from error
        if not isinstance(row, dict):
            raise ValueError(f'Dòng {line_no}: cần một object.')
        question = row.get('question')
        if row.get('template') or (isinstance(question, str) and TEMPLATE_MARKER in question.upper()):
            raise ValueError(f'Dòng {line_no}: hãy xóa dòng ví dụ trong template.')
        author = row.get('author')
        if not isinstance(author, str) or not author.strip():
            raise ValueError(f'Dòng {line_no}: thiếu author.')
        key = normalize_question(question) if isinstance(question, str) else ''
        if not key:
            raise ValueError(f'Dòng {line_no}: thiếu question.')
        if key in development or key in questions:
            raise ValueError(f'Dòng {line_no}: câu hỏi trùng tập phát triển hoặc một dòng trước.')
        if not isinstance(row.get('expected_action'), str) or row['expected_action'] not in ACTIONS:
            raise ValueError(f'Dòng {line_no}: expected_action không hợp lệ.')
        labels = row.get('labels')
        if not isinstance(labels, dict) or (row['expected_action'] in {'answer','no_match'} and not labels):
            raise ValueError(f'Dòng {line_no}: cần labels độc lập để tạo tập đáp án.')
        if labels.keys()-LABEL_FIELDS:
            raise ValueError(f'Dòng {line_no}: có cột nhãn ngoài schema v3.')
        category=labels.get('category')
        if category is not None and (not isinstance(category,str) or category not in CATEGORIES):
            raise ValueError(f'Dòng {line_no}: category ngoài schema v3, dùng subtype cho loại con.')
        budget=labels.get('budget')
        if budget is not None and (type(budget) not in {int,float} or not math.isfinite(budget)
                                   or budget<=0 or labels.get('budget_mode') not in ('under','cap','about')):
            raise ValueError(f'Dòng {line_no}: budget dương cần budget_mode under/cap/about.')
        from evaluation.build_retrieval_set_v3 import SQL_TERMS
        subtype=labels.get('subtype')
        if subtype is not None and (not isinstance(subtype,str) or subtype not in SQL_TERMS):
            raise ValueError(f'Dòng {line_no}: subtype ngoài schema v3.')
        sample_id = row.get('id', f'heldout-{line_no:04d}')
        if not isinstance(sample_id,str) or not sample_id.strip() or sample_id in ids:
            raise ValueError(f'Dòng {line_no}: id rỗng hoặc trùng.')
        group = row.get('group', 'decision' if row['expected_action']=='clarify' else 'heldout_search')
        if not isinstance(group, str) or group in {'all', 'distinguishing', 'broad'} or not group.strip():
            raise ValueError(f'Dòng {line_no}: group không hợp lệ.')
        base = row.get('base_product_id', labels.get('base_product_id'))
        if group=='outfit':
            companions=labels.get('complement_categories')
            if (type(base) is not int or not 1<=base<2**63 or not isinstance(companions,list) or not companions
                    or any(item not in ('áo','quần','áo khoác','đầm & váy') for item in companions)):
                raise ValueError(f'Dòng {line_no}: outfit cần base_product_id và complement_categories hợp lệ.')
        elif base is not None:
            raise ValueError(f'Dòng {line_no}: base_product_id chỉ dùng cho group outfit.')
        questions.add(key)
        ids.add(sample_id)
        rows.append({'id':sample_id,'group':group,'question':question,'labels':labels,
                     'expected_action':row['expected_action'],'base_product_id':base})
    if not rows:
        raise ValueError('File không có mẫu held-out.')
    return rows


def source_hash(root, directory):
    """Hash working-tree source and migrations, including untracked code."""
    digest = hashlib.sha256()
    for path in sorted((root/directory).rglob('*')):
        if path.suffix in {'.py','.sql'} and path.is_file() and not path.is_symlink():
            digest.update(path.relative_to(root).as_posix().encode('utf-8') + b'\0')
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def git_head(root):
    try:
        result = subprocess.run(['git', 'rev-parse', '--verify', 'HEAD'], cwd=root,
                                capture_output=True, text=True, timeout=5, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def git_status(root, *paths):
    try:
        args=['git','status','--porcelain=v1','--untracked-files=all']
        if paths:
            args.extend(('--',*paths))
        return subprocess.run(args,cwd=root,capture_output=True,text=True,timeout=10,check=True).stdout.splitlines()
    except (OSError,subprocess.SubprocessError):
        return None


def question_fingerprints(rows):
    return sorted({hashlib.sha256(normalize_question(row["question"]).encode("utf-8")).hexdigest()
                   for row in rows})


def known_exposure(rows, data_dir):
    keys = set(question_fingerprints(rows))
    overlaps = {}
    for name in EXPOSED_DATASETS:
        path = data_dir / (name + ".jsonl")
        known = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        count = len(keys.intersection(question_fingerprints(known)))
        if count:
            overlaps[name] = count
    return overlaps


def reserve_run(path, entry, rerun_reason=None):
    """Claim an input hash before scoring. An interrupted run still counts."""
    path.parent.mkdir(parents=True,exist_ok=True)
    lock=path.with_suffix(path.suffix+'.lock')
    try:
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError as error:
        raise ValueError('RUNLOG đang khóa; kiểm tra tiến trình chấm đang chạy.') from error
    os.close(fd)
    try:
        old=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()] if path.exists() else []
        current_questions = set(entry.get('question_fingerprints', []))
        repeated = bool(entry.get('known_exposure')) or any(
            row['golden_set_sha256'] == entry['golden_set_sha256']
            or current_questions.intersection(row.get('question_fingerprints', []))
            for row in old
        )
        if repeated and not (rerun_reason and rerun_reason.strip()):
            raise ValueError('Hash hoặc câu hỏi đã được chấm/đã lộ; cần --rerun-reason "<lý do>".')
        record={**entry,'run_label':RERUN_LABEL if repeated else 'FROZEN',
                'rerun_reason':rerun_reason.strip() if repeated else None}
        with path.open('a',encoding='utf-8',newline='\n') as stream:
            stream.write(json.dumps(record,ensure_ascii=False)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        return record
    finally:
        lock.unlink()


def print_validation(report):
    for sample in report['samples']:
        print(json.dumps(sample,ensure_ascii=False))
    if report['pairs']:
        import csv
        fields=tuple(report['pairs'][0])
        writer=csv.DictWriter(sys.stdout,fieldnames=fields,delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(report['pairs'])
    print(json.dumps({'summary':report['summary'],'warnings':report['warnings']},ensure_ascii=False))
    for error in report['blocking_errors']:
        print(error)
    print('VALIDATOR: BLOCKED' if report['blocking_errors'] else 'VALIDATOR: PASS')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jsonl', type=Path)
    parser.add_argument('--results-dir', type=Path, default=ROOT/'evaluation/results/heldout')
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--validate-only', action='store_true')
    mode.add_argument('--confirm-frozen', action='store_true')
    parser.add_argument('--rerun-reason')
    args = parser.parse_args()
    require_explicit_temp_db()
    if args.jsonl.suffix.lower()!='.jsonl' or args.jsonl.resolve().suffix.lower()!='.jsonl':
        parser.error('Cần file .jsonl do nhóm cung cấp.')
    try:
        content = args.jsonl.read_bytes()
        development_paths = [ROOT/'evaluation/data'/f'{name}.jsonl' for name in (
            'retrieval_set_v2','retrieval_set_v2_pre_H1','retrieval_set_v3','retrieval_set_v4','golden_set','dev_v5',
        )]
        development = [(path.name,[json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()])
                       for path in development_paths]
        with temporary_seed_catalog() as conn:
            rows,report=validate_file(content.decode('utf-8-sig'),development,conn,validate_heldout,normalize_question)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    exposure = known_exposure(rows, ROOT / 'evaluation/data')
    if exposure:
        report['warnings'].append('Trùng cohort đã lộ: ' + json.dumps(exposure, ensure_ascii=False)
                                  + '; chỉ được báo cáo như rerun không độc lập.')
    print_validation(report)
    if report['blocking_errors']:
        return 2
    if args.validate_only:
        return 0
    print(WARNING, file=sys.stderr)
    changed=git_status(ROOT,'services','database')
    if changed:
        print('Cảnh báo: services/ hoặc database/ có thay đổi chưa commit.',file=sys.stderr)
    metadata = {'heldout':True, 'independence_warning':WARNING, 'git_commit':git_head(ROOT),
                'golden_set_sha256':hashlib.sha256(content).hexdigest(),
                'question_fingerprints':question_fingerprints(rows),
                'known_exposure':exposure,
                'source_sha256':{name:source_hash(ROOT,name) for name in ('services','database')},
                'working_tree':git_status(ROOT), 'source_working_tree':changed,
                'run_at_utc':datetime.now(timezone.utc).isoformat(),
                'command':'python evaluation/run_heldout_eval.py --confirm-frozen <team.jsonl>'}
    try:
        metadata=reserve_run(RUNLOG,metadata,args.rerun_reason)
    except (OSError,ValueError) as error:
        parser.error(str(error))
    print(metadata['run_label'])
    evaluate_retrieval(rows, args.jsonl, output_prefix='heldout', output_dir=args.results_dir,
                       derive_references=True, extra_metadata=metadata)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
