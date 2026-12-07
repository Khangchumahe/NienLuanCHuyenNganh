"""Derive I-series labels from checked annotations and a temporary seed catalog."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.safety import require_explicit_temp_db

# Written from the questions, independently of the runtime parser.
SUBTYPES = {
    'so_mi': (3, 14, 22, 30, 34, 38, 45, 52, 60, 61, 68, 88, 91, 98, 113),
    'ao_thun': (20, 51, 71), 'quan_jeans': (8, 23, 28, 42, 46, 62, 69, 72, 78, 93, 96),
    'quan_short': (57,), 'blazer': (58,), 'cardigan': (54,), 'polo': (56, 70, 79, 95),
    'dam': (6, 15, 25, 35, 40, 47, 59, 65, 74, 80, 85, 94),
    'chan_vay': (115,), 'blouse': (117,), 'quan_tay': (101, 102),
}
UNDER = {11, 12, 16, 19, 41, 44, 45, 46, 47, 48, 61, 63, 67, 91, 92, 93, 96, 97, 99, 100}
ABOUT = {17, 20, 62}
SOFT_ADD = {25, 58, 59, 77}
SOFT_REMOVE = {112, 114, 115}  # 112 has an explicit hard style rule.
BASE_FIX = {108: 36, 109: 46, 110: 41}
UNDECIDED = {
    10: '“Váy nữ” có thể là đầm, chân váy hoặc cả hai.',
    39: '“Xanh” chỉ navy hay mọi sắc xanh?', 43: 'Có nên hỏi loại món hay trả cả áo và đầm?',
    55: '“Váy midi” có thể nghĩa là đầm midi hoặc chân váy midi.',
    64: '“Khoảng … trở xuống” có ngưỡng dưới hay chỉ trần?',
    66: '“Tầm … đổ lại” có ngưỡng dưới hay chỉ trần?',
    67: '“shirt” có thể nghĩa là áo nói chung hoặc sơ mi.',
    104: 'Không nêu loại món bổ trợ, cần chốt có hỏi lại không.',
    108: 'Catalog chỉ có Kaki Regular, tên khách ghi Slim Fit.',
    110: 'Catalog chỉ có Short Basic, tên khách ghi Cotton Twill.',
    111: '“Áo và quần” đòi đủ hai loại hay chấp nhận một trong hai?',
}
SQL_TERMS = {
    'so_mi': 'so mi', 'ao_thun': 'ao thun', 'quan_jeans': 'quan jeans',
    'quan_short': 'quan short', 'blazer': 'blazer', 'cardigan': 'cardigan',
    'polo': 'polo', 'dam': 'dam', 'chan_vay': 'chan vay', 'blouse': 'blouse', 'quan_tay': 'quan tay',
}


def eligible(conn, labels, base_product_id=None, *, strict=False):
    conditions = ['p.is_published=1']
    args = []

    def add(sql, *values):
        conditions.append(sql)
        args.extend(values)

    if base_product_id is not None:
        base = conn.execute('SELECT category_id,name FROM products WHERE id=?', (base_product_id,)).fetchone()
        if base is None:
            return []
        add('p.category_id<>?', base['category_id'])
        cat_sql = {'áo': "instr(fold_vn(c.name),'ao')>0 AND instr(fold_vn(c.name),'khoac')=0",
                   'quần': "instr(fold_vn(c.name),'quan')>0",
                   'đầm & váy': "instr(fold_vn(c.name),'dam')>0",
                   'áo khoác': "instr(fold_vn(c.name),'khoac')>0"}
        add('(' + ' OR '.join(f'({cat_sql[c]})' for c in labels['complement_categories']) + ')')
        if ' Nam ' in base['name'] or ' Nữ ' in base['name']:
            add('instr(fold_vn(c.name),?)=0', 'nu' if ' Nam ' in base['name'] else 'nam')
        if labels.get('style'):
            add('p.style=?', labels['style'])
    else:
        category = labels.get('category')
        if category in {'áo','áo nam','áo nữ','sơ mi','sơ mi nam','sơ mi nữ'}:
            add("instr(fold_vn(c.name),'ao')>0")
        elif category in {'quần','quần nam','quần nữ'}:
            add("instr(fold_vn(c.name),'quan')>0")
        elif category == 'áo khoác':
            add("instr(fold_vn(c.name),'khoac')>0")
        elif category == 'đầm & váy':
            add("instr(fold_vn(c.name),'dam')>0")
        if category and category.endswith((' nam',' nữ')):
            add('instr(fold_vn(c.name),?)>0', 'nam' if category.endswith(' nam') else 'nu')
    if labels.get('subtype'):
        add("instr(' ' || fold_vn(p.name) || ' ', ?) > 0", ' ' + SQL_TERMS[labels['subtype']] + ' ')
    budget = labels.get('budget')
    if budget is not None:
        mode = labels['budget_mode']
        if mode == 'about':
            add('COALESCE(p.discount_price,p.price) BETWEEN ? AND ?', budget * 85 / 100, budget * 115 / 100)
        else:
            add('COALESCE(p.discount_price,p.price) ' + ('< ?' if mode == 'under' else '<= ?'), budget)
    material = labels.get('material')
    if material:
        materials = material if isinstance(material,list) else [material]
        for value in materials:
            add('has_fabric(p.material,?)', value)
        if (strict or labels.get('exact_material')) and len(materials) == 1:
            add("instr(' ' || fold_vn(p.material) || ' ',' pha ')=0")
    variant = ['v.product_id=p.id','v.stock_quantity>=?']
    values = [labels.get('stock_min',1)]
    if labels.get('stock_max') is not None:
        variant.append('v.stock_quantity<=?'); values.append(labels['stock_max'])
    if labels.get('color'):
        variant.append('instr(fold_vn(v.color),fold_vn(?))>0'); values.append(labels['color'])
    if labels.get('size'):
        variant.append('normalize_size(v.size)=normalize_size(?)'); values.append(labels['size'])
    add('EXISTS (SELECT 1 FROM product_variants v WHERE ' + ' AND '.join(variant) + ')', *values)
    query = 'SELECT p.id FROM products p JOIN categories c ON c.id=p.category_id WHERE '
    return [row[0] for row in conn.execute(query + ' AND '.join(conditions) + ' ORDER BY p.id', args)]


STOCK = [
    ('Có áo thun nam đen size M nào đã hết hàng không shop?', 'áo nam', 'ao_thun','đen','M',0),
    ('Sơ mi nam trắng size S còn tối đa 20 cái có mẫu nào ko?', 'sơ mi nam','so_mi','trắng','S',20),
    ('Quần short nữ be size L nào đã hết hàng vậy?', 'quần nữ','quan_short','be','L',0),
    ('Shop có quần jeans nữ xanh navy size XL còn không quá 15 chiếc ko?', 'quần nữ','quan_jeans','xanh navy','XL',15),
    ('Đầm nâu size M còn tối đa 15 cái thì cho mình xem nha', 'đầm & váy','dam','nâu','M',15),
    ('Cho mình xem áo khoác trắng XL đã hết hàng với', 'áo khoác',None,'trắng','XL',0),
    ('Polo nữ be size S còn không quá 18 chiếc có mẫu nào?', 'áo nữ','polo','be','S',18),
    ('Áo blouse nữ đen size M nào hết hàng rồi ạ?', 'áo nữ','blouse','đen','M',0),
    ('Chân váy nâu size L còn tối đa 12 cái thì gửi mẫu giúp em', 'đầm & váy','chan_vay','nâu','L',12),
    ('Áo khoác xanh navy size M còn không quá 1 cái có mẫu nào ko?', 'áo khoác',None,'xanh navy','M',1),
]
NATURAL = [
    ('shop oi ao thun nam den cotton nguyen chat size M con ko', 'áo nam','ao_thun','đen','M',None,None),
    ('cho em quần short nữ trắng size S 350k đổ lại nha', 'quần nữ','quan_short','trắng','S',350000,'cap'),
    ('có đầm nâu size M tầm 600k ko shop', 'đầm & váy','dam','nâu','M',600000,'about'),
    ('ao polo nu mau be size L duoi 500k nha', 'áo nữ','polo','be','L',500000,'under'),
    ('so mi nam trang size XL, 450k đổ lại á', 'sơ mi nam','so_mi','trắng','XL',450000,'cap'),
    ('bên mình còn quần jean đen size M tầm 500k hong', 'quần','quan_jeans','đen','M',500000,'about'),
    ('mình kiếm áo khoác navy size L, dưới 700k có ko', 'áo khoác',None,'xanh navy','L',700000,'under'),
    ('chon ho em chan vay mau nau size S voi', 'đầm & váy','chan_vay','nâu','S',None,None),
    ('blouse nữ trắng size M dưới 400k còn hong a', 'áo nữ','blouse','trắng','M',400000,'under'),
    ('có cái quần short nam đen size XL tầm 260k ko ạ', 'quần nam','quan_short','đen','XL',260000,'about'),
]


def build_rows(conn, old):
    for row in old:
        n = int(row['id'].rsplit('-',1)[-1])
        labels = row['labels']
        changes = []

        def annotate(field, value, reason):
            if labels.get(field) != value:
                changes.append({'field':field,'before':labels.get(field),'after':value,'reason':reason})
            labels[field] = value

        subtype = next((name for name, ids in SUBTYPES.items() if n in ids), None)
        annotate('subtype', subtype, 'Loại món cụ thể có trong câu hỏi.')
        if labels.get('budget') is not None:
            annotate('budget_mode','under' if n in UNDER else 'about' if n in ABOUT else 'cap',
                     'Phân biệt dưới, khoảng ±15% và trần bao gồm.')
        if n in SOFT_ADD | SOFT_REMOVE:
            annotate('soft_intent',n in SOFT_ADD,'Chỉ gắn cho yêu cầu của khách bên ngoài tên mẫu hoặc style cứng.')
        if labels.get('style'):
            annotate('soft_intent',False,'Style cứng không trùng soft intent.')
        if n in BASE_FIX:
            base_id = BASE_FIX[n]
            p = conn.execute('SELECT name FROM products WHERE id=?',(base_id,)).fetchone()
            annotate('base_product_id',base_id,'ID cũ trỏ sang mẫu khác tên trong câu.')
            annotate('base_product',p['name'],'Chọn listing tương ứng với mẫu khách nhắc.')
            row['base_product_id'] = base_id
        if n == 112:
            annotate('complement_categories',['áo'],'Câu chỉ yêu cầu áo, không yêu cầu quần.')
        labels['exact_material'] = False
        row['label_changes'] = changes
        row['action_reason'] = UNDECIDED.get(n)
        row['expected_action'] = 'undecided' if n in UNDECIDED else None
    for i, (question,cat,subtype,color,size,stock_max) in enumerate(STOCK,1):
        old.append({'id':f'retrieval-i-stock-{i:02}', 'group':'stock', 'question':question,
                    'labels':{'category':cat,'subtype':subtype,'color':color,'size':size,
                              'stock_min':1 if stock_max else 0,'stock_max':stock_max,'in_stock':bool(stock_max),
                              'exact_material':False}, 'reviewed_by':None})
    for i, (question,cat,subtype,color,size,budget,mode) in enumerate(NATURAL,1):
        material = {'material':'cotton','exact_material':True} if i == 1 else {'exact_material':False}
        old.append({'id':f'retrieval-i-natural-{i:02}', 'group':'natural', 'question':question,
                    'labels':{'category':cat,'subtype':subtype,'color':color,'size':size,'budget':budget,
                              'budget_mode':mode,'in_stock':True,**material}, 'reviewed_by':None})
    for i, (question, reason) in enumerate([
        ('Có món nào phối cùng cái áo hôm bữa không shop?', 'Thiếu tên món gốc.'),
        ('Tư vấn phối đồ giúp em với', 'Chưa có tên món hoặc yêu cầu tìm kiếm cụ thể.'),
    ],1):
        old.append({'id':f'retrieval-i-clarify-{i:02}', 'group':'decision', 'question':question,
                    'labels':{},'expected_action':'clarify','action_reason':reason,'reviewed_by':None})
    for row in old:
        labels = row['labels']
        labels.setdefault('soft_intent',False)
        labels.setdefault('exact_material',False)
        labels.setdefault('in_stock',True)
        if row.get('expected_action') == 'clarify':
            row['relevant_ids'] = row['strict_relevant_ids'] = []
            continue
        row['relevant_ids'] = eligible(conn,labels,row.get('base_product_id'))
        row['strict_relevant_ids'] = eligible(conn,labels,row.get('base_product_id'),strict=True)
        if not row.get('expected_action'):
            row['expected_action'] = 'answer' if row['relevant_ids'] else 'no_match'
            row['action_reason'] = 'Có món thỏa nhãn SQL.' if row['relevant_ids'] else 'Seed không có món thỏa nhãn SQL.'
        if row['id'].endswith('-001'):
            row['label_changes'].append({'field':'gender','before':'Nam theo nhãn, hệ thống cho cả unisex',
                                         'after':'Nam theo danh mục','reason':'Áo nam là yêu cầu rõ. ID 71–75 là cardigan unisex, giữ ngoài nhãn.'})
    return old


def main():
    require_explicit_temp_db()
    from seed_products import seed_catalog
    source = ROOT/'evaluation/data/retrieval_set_v2.jsonl'
    old = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines() if line.strip()]
    with tempfile.TemporaryDirectory(prefix='aura-i-catalog-') as tmp:
        db = Path(tmp)/'seed.sqlite'
        os.environ['AURA_DB_PATH'] = str(db)
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database.db import get_db_connection
        conn = get_db_connection()
        try:
            rows = build_rows(conn,old)
        finally:
            conn.close()
    output = source.with_name('retrieval_set_v3.jsonl')
    output.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')
    metadata = {'N':len(rows),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'reviewed_by':None,
                'budget':'under <; cap <=; about ±15% inclusive; explicit suffix cap wins',
                'subtype':'independent name tokens; ambiguous meanings are undecided',
                'material':'broad: contains each requested fiber; strict single fiber: no pha; exact_material opts in',
                'stock':'same color/size variant; terms still out of stock use 0; low stock uses stated quantity'}
    output.with_suffix('.metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(metadata,ensure_ascii=False))


if __name__ == '__main__':
    main()
