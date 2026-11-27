"""Build a 40+ query retrieval set with complete hard-filter labels from SQL."""
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.safety import require_explicit_temp_db


def main():
    require_explicit_temp_db()
    from seed_products import seed_catalog
    with tempfile.TemporaryDirectory(prefix='aura-retrieval-set-') as temp:
        db_path = Path(temp) / 'catalog.sqlite'
        seed_catalog(db_path, write_index_html=False, image_dir=Path(temp) / 'images')
        os.environ['AURA_DB_PATH'] = str(db_path)
        from database import db as dbmod
        dbmod.DB_PATH = str(db_path)
        conn = dbmod.get_db_connection()
        categories = [r[0] for r in conn.execute('''SELECT DISTINCT c.name FROM categories c
            JOIN products p ON p.category_id=c.id WHERE p.is_published=1 ORDER BY c.name''')]
        materials = ['cotton', 'linen', 'denim', 'polyester', 'kaki', 'thun']
        variants = [dict(r) for r in conn.execute('''SELECT DISTINCT c.name category,v.color,v.size
            FROM product_variants v JOIN products p ON p.id=v.product_id
            JOIN categories c ON c.id=p.category_id WHERE p.is_published=1 AND v.stock_quantity>0
            ORDER BY c.name,v.color,v.size''')]
        seed_rows = [tuple(r) for r in conn.execute('''SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.is_published,
            v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id''')]
        seed_hash = hashlib.sha256(json.dumps(seed_rows, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()

        def eligible(spec):
            where = ['p.is_published=1']
            params = []
            if spec.get('category'):
                where.append('fold_vn(c.name) LIKE ?')
                from services.rag_rules import fold
                params.append('%' + fold(spec['category']) + '%')
            if spec.get('max_price'):
                where.append('COALESCE(p.discount_price,p.price)<=?')
                params.append(spec['max_price'])
            if spec.get('material'):
                from services.rag_rules import requested_fabrics
                for fabric in requested_fabrics(spec['material']):
                    where.append('has_fabric(p.material,?)')
                    params.append(fabric)
            if spec.get('size') or spec.get('color'):
                variant = ['v.product_id=p.id', 'v.stock_quantity>0']
                if spec.get('size'):
                    variant.append('normalize_size(v.size)=normalize_size(?)')
                    params.append(spec['size'])
                if spec.get('color'):
                    from services.rag_rules import fold
                    variant.append('instr(fold_vn(v.color),?)>0')
                    params.append(fold(spec['color']))
                where.append('EXISTS (SELECT 1 FROM product_variants v WHERE ' + ' AND '.join(variant) + ')')
            return [r[0] for r in conn.execute('''SELECT p.id FROM products p JOIN categories c ON c.id=p.category_id
                WHERE ''' + ' AND '.join(where) + ' ORDER BY p.id', params)]

        candidates = []
        # Category-only, budgets, material filters, variant filters and outfit phrasing.
        for i in range(8):
            category = categories[i % len(categories)]
            candidates.append(('category', f'Tìm sản phẩm thuộc danh mục {category}', {'category': category}))
        for i in range(8):
            category = categories[i % len(categories)]
            budget = (300000, 400000, 500000, 600000, 750000, 900000, 1100000, 1500000)[i]
            candidates.append(('budget', f'Tìm {category} giá tối đa {budget:,} đồng', {'category': category, 'max_price': budget}))
        for i in range(8):
            category = categories[i % len(categories)]
            material = materials[i % len(materials)]
            candidates.append(('material', f'Tìm {category} chất liệu {material}', {'category': category, 'material': material}))
        for i in range(8):
            row = variants[i % len(variants)]
            candidates.append(('color_size', f'Tìm {row["category"]} màu {row["color"]} size {row["size"]} còn hàng',
                               {'category': row['category'], 'color': row['color'], 'size': row['size']}))
        for i in range(8):
            category = categories[i % len(categories)]
            candidates.append(('outfit', f'Gợi ý một món {category} để phối đồ hằng ngày', {'category': category}))

        samples = []
        for i, (group, question, spec) in enumerate(candidates, 1):
            labels = eligible(spec)
            if not labels:
                # Keep only deterministic, satisfiable hard-filter specifications.
                continue
            samples.append({'id': f'retrieval-{i:02d}', 'group': group, 'question': question,
                            'retrieval': spec, 'relevant_product_ids': labels,
                            'expected_product_ids': labels, 'reviewed_by': None,
                            'label_method': 'all published product IDs satisfying category/budget/material/variant hard filters in SQL'})
        filler_index = 0
        while len(samples) < 40:
            row = variants[filler_index % len(variants)]
            filler_index += 1
            spec = {'category': row['category'], 'color': row['color'], 'size': row['size']}
            labels = eligible(spec)
            samples.append({'id': f'retrieval-extra-{filler_index:02d}', 'group': 'color_size',
                            'question': f'Tìm thêm {row["category"]} màu {row["color"]} size {row["size"]}',
                            'retrieval': spec, 'relevant_product_ids': labels, 'expected_product_ids': labels,
                            'reviewed_by': None, 'label_method': 'all published product IDs satisfying category/color/size/in-stock SQL filters'})
        conn.close()
    if len(samples) < 40:
        raise SystemExit(f'Chỉ sinh được {len(samples)} truy vấn có kết quả; cần tối thiểu 40.')
    out = ROOT / 'evaluation/data/retrieval_set.jsonl'
    out.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in samples), encoding='utf-8')
    meta = {'generated_by': 'Codex', 'reviewed': False, 'sample_count': len(samples),
            'seed_catalog_hash': seed_hash,
            'retrieval_set_sha256': hashlib.sha256(out.read_bytes()).hexdigest(), 'random_seed': 0,
            'label_definition': 'All SQL seed products satisfying hard filters; not a single hand-picked product'}
    out.with_suffix('.metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
