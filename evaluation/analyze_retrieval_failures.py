"""Explain the first ten legacy product-search labels without changing them."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.safety import require_explicit_temp_db


def main():
    require_explicit_temp_db()
    parser = argparse.ArgumentParser()
    parser.add_argument('--result', required=True)
    args = parser.parse_args()
    result = json.loads(Path(args.result).read_text(encoding='utf-8'))
    records = {r['id']: r for r in result['records']}
    samples = [json.loads(line) for line in (ROOT / 'evaluation/data/golden_set.jsonl').read_text(encoding='utf-8').splitlines() if line]
    product_samples = [row for row in samples if row['group'] == 'product_search']
    with tempfile.TemporaryDirectory(prefix='aura-retrieval-analysis-') as tmp:
        db_path = Path(tmp) / 'seed.sqlite'
        from seed_products import seed_catalog
        seed_catalog(db_path, write_index_html=False, image_dir=Path(tmp) / 'images')
        os.environ['AURA_DB_PATH'] = str(db_path)
        from database import db as dbmod
        dbmod.DB_PATH = str(db_path)
        conn = dbmod.get_db_connection()
        out_rows = []
        for sample in product_samples:
            spec = sample.get('retrieval') or {}
            where = ['p.is_published=1', 'EXISTS (SELECT 1 FROM product_variants x WHERE x.product_id=p.id AND x.stock_quantity>0)']
            params = []
            from services.rag_rules import fold, requested_fabrics
            if spec.get('category'):
                category = fold(spec['category'])
                if category == 'so mi':
                    where.append('fold_vn(p.name) LIKE ?'); params.append('%so mi%')
                elif 'dam' in category:
                    where.append("instr(fold_vn(c.name),'dam')>0")
                    if 'nu' in category: where.append("instr(fold_vn(c.name),'nu')>0")
                elif category in ('ao khoac', 'ao'):
                    if category == 'ao khoac':
                        where.append("(instr(fold_vn(c.name),'khoac')>0 OR instr(fold_vn(p.name),'khoac')>0 OR instr(fold_vn(p.name),'blazer')>0)")
                    else: where.append("instr(fold_vn(c.name),'ao')>0 AND instr(fold_vn(c.name),'quan')=0 AND instr(fold_vn(c.name),'dam')=0")
                else:
                    where.append('fold_vn(c.name) LIKE ?'); params.append('%'+category+'%')
            if spec.get('max_price'):
                where.append('COALESCE(p.discount_price,p.price)<=?'); params.append(spec['max_price'])
            for fabric in dict.fromkeys(requested_fabrics(spec.get('material') or spec.get('keyword',''))):
                where.append('has_fabric(p.material,?)'); params.append(fabric)
            if spec.get('size') or spec.get('color'):
                variant = ['v.product_id=p.id','v.stock_quantity>0']
                if spec.get('size'):
                    variant.append('normalize_size(v.size)=normalize_size(?)'); params.append(spec['size'])
                if spec.get('color'):
                    variant.append('instr(fold_vn(v.color),?)>0'); params.append(fold(spec['color']))
                where.append('EXISTS (SELECT 1 FROM product_variants v WHERE '+' AND '.join(variant)+')')
            eligible_rows = conn.execute('SELECT p.id,p.name FROM products p JOIN categories c ON c.id=p.category_id WHERE '+' AND '.join(where)+' ORDER BY p.id',params).fetchall()
            eligible_ids = {r['id'] for r in eligible_rows}
            expected = set(sample.get('expected_product_ids', []))
            record = records[sample['id']]
            retrieved = record.get('system_ranked_ids', [])[:5]
            names = {r['id']:r['name'] for r in conn.execute('SELECT id,name FROM products')}
            if not eligible_ids:
                cause = 'dữ liệu seed thiếu'
            elif any(pid not in eligible_ids for pid in retrieved):
                cause = 'retriever sai ràng buộc cứng'
            elif not spec.get('category') and not any(spec.get(k) for k in ('max_price','material','size','color')):
                cause = 'câu mơ hồ'
            elif not expected.issubset(eligible_ids):
                cause = 'nhãn sai điều kiện; cần rà lại nhãn gốc'
            elif len(eligible_ids) > len(expected):
                cause = 'nhãn quá chặt (chỉ gán một ID dù có nhiều sản phẩm hợp lệ)'
                if not retrieved:
                    cause += '; retriever cũng trả rỗng dù SQL có kết quả'
            elif expected and not set(retrieved).intersection(expected):
                cause = 'retriever không đưa nhãn vào top 5'
            else:
                cause = 'không thấy lỗi theo hard filters; cần rà ý nghĩa câu hỏi/reference'
            out_rows.append({'id':sample['id'],'question':sample['question'],'expected':sorted(expected),
                             'retrieved_top5':retrieved,'retrieved_names':[names.get(i,str(i)) for i in retrieved],
                             'eligible_ids':sorted(eligible_ids),'cause':cause})
        conn.close()
    out=ROOT/'evaluation/results/retrieval_failure_analysis.json'
    out.write_text(json.dumps({'N':len(out_rows),'source_result':str(Path(args.result)),'records':out_rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['| Câu hỏi | Expected đang gắn nhãn | Retrieved top 5 | Nguyên nhân |','|---|---:|---|---|']
    for row in out_rows:
        lines.append('| '+row['question'].replace('|','\\|')+' | '+', '.join(map(str,row['expected']))+' | '+', '.join(f"{i}: {n}" for i,n in zip(row['retrieved_top5'],row['retrieved_names']))+' | '+row['cause']+' |')
    (ROOT/'evaluation/results/retrieval_failure_analysis.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'N':len(out_rows),'json':str(out),'markdown':str(ROOT/'evaluation/results/retrieval_failure_analysis.md')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
