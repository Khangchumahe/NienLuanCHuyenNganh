"""Create independent, manually authored retrieval labels and SQL relevant IDs."""
import hashlib, json, os, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db

# Labels are authored here independently of the rules parser. SQL below only expands them to IDs.
CASES = [
('category','Tìm giúp mình áo nam mặc hằng ngày',{'category':'áo nam'}),
('category','Shop còn những mẫu áo nữ nào vậy?',{'category':'áo nữ','in_stock':True}),
('category','Mình cần một chiếc áo sơ mi đi làm',{'category':'sơ mi'}),
('category','Cho xem áo khoác nhẹ để đi chơi',{'category':'áo khoác'}),
('category','Có mẫu quần nam nào không shop',{'category':'quần nam'}),
('category','Tôi muốn tìm đầm dự tiệc',{'category':'đầm & váy'}),
('category','ao nu phong cach cong so',{'category':'áo nữ'}),
('category','Gợi ý quần jean nam',{'category':'quần nam','material':'denim'}),
('category','Mình muốn xem áo công sở',{'category':'áo'}),
('category','Váy nữ nào đang có sẵn?',{'category':'đầm & váy','in_stock':True}),
('budget','Tìm áo có giá dưới 500k',{'category':'áo','budget':500000}),
('budget','Quần dưới 600 nghìn cho mình nhé',{'category':'quần','budget':600000}),
('budget','Áo khoác tối đa 900000 đồng',{'category':'áo khoác','budget':900000}),
('budget','Áo sơ mi ngân sách 450k',{'category':'sơ mi','budget':450000}),
('budget','Đầm giá không quá 700.000đ',{'category':'đầm & váy','budget':700000}),
('budget','ao nam duoi 500k',{'category':'áo nam','budget':500000}),
('budget','Mình có khoảng 350 nghìn, tìm áo nhé',{'category':'áo','budget':350000}),
('budget','Quần nữ giá 800k đổ lại',{'category':'quần nữ','budget':800000}),
('budget','Cho xin áo khoác dưới 1 triệu',{'category':'áo khoác','budget':1000000}),
('budget','Tìm áo thun tầm 300000 đồng',{'category':'áo','budget':300000}),
('material','Áo cotton mặc đi làm có mẫu nào?',{'category':'áo','material':'cotton'}),
('material','Tìm áo sơ mi linen giúp mình',{'category':'sơ mi','material':'linen'}),
('material','Quần chất denim hoặc jeans',{'category':'quần','material':'denim'}),
('material','Áo khoác polyester nhé',{'category':'áo khoác','material':'polyester'}),
('material','Đầm viscose cho ngày nóng',{'category':'đầm & váy','material':'viscose'}),
('material','ao cotton cong so',{'category':'áo','material':'cotton'}),
('material','Cho mình xem áo linen',{'category':'áo','material':'linen'}),
('material','Quần jeans chất bò',{'category':'quần','material':'denim'}),
('material','Áo khoác bằng polyester',{'category':'áo khoác','material':'polyester'}),
('material','Có mẫu áo sơ mi cotton không?',{'category':'sơ mi','material':'cotton'}),
('color_size','Áo màu đen size M còn hàng không?',{'category':'áo','color':'đen','size':'M','in_stock':True}),
('color_size','Quần màu be size L nhé',{'category':'quần','color':'be','size':'L'}),
('color_size','Áo khoác màu trắng size XL',{'category':'áo khoác','color':'trắng','size':'XL'}),
('color_size','Sơ mi màu xanh navy size S còn hàng',{'category':'sơ mi','color':'xanh navy','size':'S','in_stock':True}),
('color_size','Đầm màu nâu size M',{'category':'đầm & váy','color':'nâu','size':'M'}),
('color_size','ao mau trang size M',{'category':'áo','color':'trắng','size':'M'}),
('color_size','Quần đen size XL còn nhé',{'category':'quần','color':'đen','size':'XL','in_stock':True}),
('color_size','Áo sơ mi màu be size L',{'category':'sơ mi','color':'be','size':'L'}),
('color_size','Áo khoác màu xanh size M',{'category':'áo khoác','color':'xanh','size':'M'}),
('color_size','Đầm trắng size S',{'category':'đầm & váy','color':'trắng','size':'S'}),
('multi_constraint','Áo cotton dưới 500k màu đen size M còn hàng',{'category':'áo','budget':500000,'material':'cotton','color':'đen','size':'M','in_stock':True}),
('multi_constraint','Quần jeans casual size XL',{'category':'quần','material':'denim','size':'XL'}),
('multi_constraint','Linen trắng size M còn hàng',{'category':None,'material':'linen','color':'trắng','size':'M','in_stock':True}),
('multi_constraint','Áo khoác polyester đen size L dưới 800k',{'category':'áo khoác','material':'polyester','color':'đen','size':'L','budget':800000}),
('multi_constraint','Áo sơ mi cotton màu be size S dưới 600k',{'category':'sơ mi','material':'cotton','color':'be','size':'S','budget':600000}),
('multi_constraint','Quần denim trắng size M giá dưới 700k',{'category':'quần','material':'denim','color':'trắng','size':'M','budget':700000}),
('multi_constraint','Đầm viscose nâu size L dưới 900k',{'category':'đầm & váy','material':'viscose','color':'nâu','size':'L','budget':900000}),
('multi_constraint','Ao cotton mau trang size S duoi 500k',{'category':'áo','material':'cotton','color':'trắng','size':'S','budget':500000}),
('multi_constraint','Quần nữ cotton be size M, không quá 650 nghìn',{'category':'quần nữ','material':'cotton','color':'be','size':'M','budget':650000}),
('multi_constraint','Áo khoác đen size XL tối đa 1 triệu',{'category':'áo khoác','color':'đen','size':'XL','budget':1000000}),
('outfit','Phối giúp mình một chiếc áo với chân váy',{'category':'áo nữ'}),
('outfit','Mặc đi làm thì phối áo sơ mi nào?',{'category':'sơ mi'}),
('outfit','Gợi ý quần jean để phối đồ dạo phố',{'category':'quần','material':'denim'}),
('outfit','Mình cần áo khoác phối với đồ mặc thường ngày',{'category':'áo khoác'}),
('outfit','Set đi tiệc có đầm nào phù hợp?',{'category':'đầm & váy'}),
('outfit','phoi ao voi quan jean mau xanh',{'category':'áo'}),
('outfit','Mix áo công sở và quần cho ngày đi làm',{'category':'áo'}),
('outfit','Phối áo khoác với quần jeans giúp mình',{'category':'áo khoác'}),
('outfit','Đi chơi cuối tuần nên phối áo gì?',{'category':'áo'}),
('outfit','Gợi ý đầm để dự tiệc tối nay',{'category':'đầm & váy'}),
]

# Added fixed, human-readable queries to bring each retrieval task to N=20.
ADDITIONAL_CASES = [
('category','Mình tìm áo thun nam basic mặc mỗi ngày',{'category':'áo nam'}),('category','Áo sơ mi nữ công sở còn mẫu nào?',{'category':'sơ mi nữ'}),('category','Cần quần dài nam để đi làm',{'category':'quần nam'}),('category','Có áo cardigan mỏng không shop?',{'category':'áo khoác'}),('category','Cho mình xem váy midi nữ',{'category':'đầm & váy'}),('category','áo polo nữ có mẫu nào vậy',{'category':'áo nữ'}),('category','Tìm quần short nữ đi biển',{'category':'quần nữ'}),('category','Áo blazer mặc dự họp',{'category':'áo khoác'}),('category','Đầm chữ A cho buổi tiệc',{'category':'đầm & váy'}),('category','Mẫu sơ mi nam nào đang bán',{'category':'sơ mi nam'}),
('budget','Áo sơ mi dưới 400k có không?',{'category':'sơ mi','budget':400000}),('budget','Tìm quần jean nam tầm 700 nghìn',{'category':'quần nam','budget':700000,'material':'denim'}),('budget','áo nữ dưới 350k nhé',{'category':'áo nữ','budget':350000}),('budget','Áo khoác khoảng 700k trở xuống',{'category':'áo khoác','budget':700000}),('budget','Đầm dự tiệc không quá 800.000đ',{'category':'đầm & váy','budget':800000}),('budget','Quần nữ tầm 450k đổ lại',{'category':'quần nữ','budget':450000}),('budget','cotton shirt dưới 300k',{'category':'áo','budget':300000,'material':'cotton'}),('budget','Sơ mi linen tối đa 550 nghìn',{'category':'sơ mi','budget':550000,'material':'linen'}),('budget','Quần denim giá <= 650k',{'category':'quần','budget':650000,'material':'denim'}),('budget','Áo polo tối đa 500000 đồng',{'category':'áo','budget':500000}),
('material','Tìm áo thun cotton compact',{'category':'áo','material':'cotton'}),('material','Quần jean nữ chất bò',{'category':'quần nữ','material':'denim'}),('material','Áo khoác len pha cotton',{'category':'áo khoác','material':['len','cotton']}),('material','Đầm polyester pha viscose',{'category':'đầm & váy','material':['polyester','viscose']}),('material','Áo làm từ nylon',{'category':'áo','material':'nylon'}),('material','Quần có spandex',{'category':'quần','material':'spandex'}),('material','Áo linen hoặc đũi thoáng mát',{'category':'áo','material':'linen'}),('material','Jeans hoặc denim nam',{'category':'quần nam','material':'denim'}),('material','Polo chất cotton pique',{'category':'áo','material':'cotton'}),('material','Đầm vải viscose',{'category':'đầm & váy','material':'viscose'}),
('color_size','áo đen size S còn hàng',{'category':'áo','color':'đen','size':'S','in_stock':True}),('color_size','Áo màu xanh navy size M',{'category':'áo','color':'xanh navy','size':'M'}),('color_size','Quần trắng size L còn nhé',{'category':'quần','color':'trắng','size':'L','in_stock':True}),('color_size','Áo khoác be size XL',{'category':'áo khoác','color':'be','size':'XL'}),('color_size','Đầm nâu size M',{'category':'đầm & váy','color':'nâu','size':'M'}),('color_size','ao xanh size L',{'category':'áo','color':'xanh','size':'L'}),('color_size','quần nữ màu trắng size S',{'category':'quần nữ','color':'trắng','size':'S'}),('color_size','Sơ mi trắng size XL còn không?',{'category':'sơ mi','color':'trắng','size':'XL','in_stock':True}),('color_size','Quần màu đen size M',{'category':'quần','color':'đen','size':'M'}),('color_size','Áo nữ màu be size S',{'category':'áo nữ','color':'be','size':'S'}),
('multi_constraint','Sơ mi cotton trắng size M dưới 500k',{'category':'sơ mi','material':'cotton','color':'trắng','size':'M','budget':500000}),('multi_constraint','ao khoac den size S duoi 600k',{'category':'áo khoác','color':'đen','size':'S','budget':600000}),('multi_constraint','Quần jean nữ xanh navy size L giá dưới 700k',{'category':'quần nữ','material':'denim','color':'xanh navy','size':'L','budget':700000}),('multi_constraint','Đầm cotton đen size XL không quá 900 nghìn',{'category':'đầm & váy','material':'cotton','color':'đen','size':'XL','budget':900000}),('multi_constraint','Polo cotton trắng size M tối đa 400k',{'category':'áo','material':'cotton','color':'trắng','size':'M','budget':400000}),('multi_constraint','Quần denim be size S dưới 550k',{'category':'quần','material':'denim','color':'be','size':'S','budget':550000}),('multi_constraint','áo linen trắng size M còn hàng dưới 500k',{'category':'áo','material':'linen','color':'trắng','size':'M','budget':500000,'in_stock':True}),('multi_constraint','Áo sơ mi nam linen màu đen size L',{'category':'sơ mi nam','material':'linen','color':'đen','size':'L'}),('multi_constraint','Quần cotton nữ màu nâu size M dưới 600k',{'category':'quần nữ','material':'cotton','color':'nâu','size':'M','budget':600000}),('multi_constraint','Áo khoác polyester xanh navy size XL dưới 1 triệu',{'category':'áo khoác','material':'polyester','color':'xanh navy','size':'XL','budget':1000000}),
]

OUTFIT_CASES = [
('Phối Áo Sơ Mi Nam Oxford Đen với quần tây đi làm',1,['quần'],False),
('Mix Áo Sơ Mi Nam Oxford Trắng với quần tây đi làm',2,['quần'],False),
('Phối Áo Thun Nam Cổ Tròn Đen với quần dạo phố',6,['quần'],False),
('Áo Polo Nam Pique Đen phối món cùng phong cách?',11,['quần','đầm & váy'],True),
('Gợi ý phối Áo Len Nam Cổ Tròn Đen với quần',16,['quần'],False),
('Áo Sơ Mi Nam Linen Đen phối quần đi biển',21,['quần'],False),
('Phối Quần Jeans Nam Straight Đen với áo',31,['áo'],False),
('Quần Kaki Nam Slim Fit Đen phối áo công sở',36,['áo'],False),
('Quần Jogger Nam Thể Thao Đen phối áo',41,['áo'],False),
('Quần Short Nam Cotton Twill Đen phối áo đi chơi',46,['áo'],False),
('Áo Khoác Bomber Unisex Đen phối áo và quần',51,['áo','quần'],False),
('Áo Khoác Denim Unisex Đen mặc cùng áo cùng phong cách',56,['áo','quần'],True),
('Áo Cardigan Unisex Len Pha Cotton Đen phối sơ mi',71,['áo'],False),
('Đầm Nữ Chữ A Thanh Lịch Đen phối áo khoác',76,['áo khoác'],False),
('Áo Sơ Mi Nữ Công Sở Đen phối chân váy',101,['đầm & váy'],False),
('Áo Thun Nữ Basic Đen phối quần dạo phố',106,['quần'],False),
('Quần Tây Nữ Ống Đứng Đen phối áo blouse',126,['áo'],False),
('Quần Jeans Nữ Ống Rộng Đen phối áo hằng ngày',131,['áo'],False),
('Quần Culottes Nữ Đen phối áo công sở',136,['áo'],False),
('Quần Short Nữ Cạp Cao Đen phối áo đi chơi',141,['áo'],False),
]

SOFT_INTENT_TERMS = (
    'đi làm', 'công sở', 'đi chơi', 'dạo phố', 'dự tiệc', 'đi biển',
    'hằng ngày', 'mỗi ngày', 'thường ngày', 'phong cách', 'đi họp',
    'nhẹ', 'casual', 'basic', 'thanh lịch', 'thể thao', 'đi chơi xa',
)

def has_soft_intent(question):
    from services.rag_rules import fold
    folded=fold(question)
    return any(fold(term) in folded for term in SOFT_INTENT_TERMS)

def eligible(conn, labels, base_product_id=None):
    from services.rag_rules import fold
    where=['p.is_published=1','EXISTS (SELECT 1 FROM product_variants av WHERE av.product_id=p.id AND av.stock_quantity>0)'];params=[]
    if base_product_id is not None:
        base=conn.execute('SELECT category_id,style,name FROM products WHERE id=? AND is_published=1',(base_product_id,)).fetchone()
        if not base: return []
        where.append('p.category_id<>?');params.append(base['category_id'])
        category_sql={'áo':"(instr(fold_vn(c.name),'ao')>0 AND instr(fold_vn(c.name),'khoac')=0)",'quần':"instr(fold_vn(c.name),'quan')>0",'đầm & váy':"(instr(fold_vn(c.name),'dam')>0 OR instr(fold_vn(c.name),'vay')>0)",'áo khoác':"instr(fold_vn(c.name),'khoac')>0"}
        targets=[category_sql[x] for x in labels.get('complement_categories',[]) if x in category_sql]
        if targets:where.append('('+' OR '.join(targets)+')')
        if labels.get('style') is not None:
            where.append('p.style=?');params.append(labels['style'])
        gender='nam' if 'nam' in fold(base['name']) else 'nữ' if 'nu' in fold(base['name']) else None
        if gender:where.append("instr(fold_vn(c.name),?)=0");params.append('nu' if gender=='nam' else 'nam')
        return [r[0] for r in conn.execute('SELECT p.id FROM products p JOIN categories c ON c.id=p.category_id WHERE '+' AND '.join(where)+' ORDER BY p.id',params)]
    cat=labels.get('category')
    if cat in ('áo','áo nam','áo nữ'):
        where.append("(instr(fold_vn(c.name),'ao')>0 OR instr(fold_vn(p.name),'ao')>0) AND instr(fold_vn(c.name),'quan')=0 AND instr(fold_vn(c.name),'dam')=0")
        gender=cat.split()[-1] if cat!='áo' else None
        if gender:where.append('instr(fold_vn(c.name),?)>0');params.append(fold(gender))
    elif cat in ('quần','quần nam','quần nữ'):
        where.append("(instr(fold_vn(c.name),'quan')>0 OR instr(fold_vn(p.name),'quan')>0)")
        gender=cat.split()[-1] if cat!='quần' else None
        if gender:where.append('instr(fold_vn(c.name),?)>0');params.append(fold(gender))
    elif cat=='áo khoác': where.append("(instr(fold_vn(c.name),'khoac')>0 OR instr(fold_vn(p.name),'khoac')>0 OR instr(fold_vn(p.name),'blazer')>0 OR instr(fold_vn(p.name),'bomber')>0)")
    elif cat in ('sơ mi','sơ mi nam','sơ mi nữ'):
        where.append("instr(fold_vn(p.name),'so mi')>0")
        if cat!='sơ mi':where.append('instr(fold_vn(c.name),?)>0');params.append(fold(cat.split()[-1]))
    elif cat=='đầm & váy': where.append("(instr(fold_vn(c.name),'dam')>0 OR instr(fold_vn(c.name),'vay')>0 OR instr(fold_vn(p.name),'dam')>0)")
    if labels.get('budget') is not None: where.append('COALESCE(p.discount_price,p.price)<=?');params.append(labels['budget'])
    if labels.get('material'):
        materials=labels['material'] if isinstance(labels['material'],list) else [labels['material']]
        where.extend(['has_fabric(p.material,?)' for _ in materials]);params.extend(materials)
    if labels.get('color') or labels.get('size'):
        variant=['v.product_id=p.id','v.stock_quantity>0']
        if labels.get('color'):variant.append('instr(fold_vn(v.color),?)>0');params.append(fold(labels['color']))
        if labels.get('size'):variant.append('normalize_size(v.size)=normalize_size(?)');params.append(labels['size'])
        where.append('EXISTS (SELECT 1 FROM product_variants v WHERE '+' AND '.join(variant)+')')
    return [r[0] for r in conn.execute('SELECT p.id FROM products p JOIN categories c ON c.id=p.category_id WHERE '+' AND '.join(where)+' ORDER BY p.id',params)]

def main():
    require_explicit_temp_db()
    from seed_products import seed_catalog
    with tempfile.TemporaryDirectory(prefix='aura-retrieval-v2-') as tmp:
        db=Path(tmp)/'seed.sqlite';seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        os.environ['AURA_DB_PATH']=str(db)
        from database import db as dbmod;dbmod.DB_PATH=str(db);conn=dbmod.get_db_connection()
        seed_rows=[tuple(r) for r in conn.execute('SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.is_published,v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id')]
        seed_hash=hashlib.sha256(json.dumps(seed_rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        samples=[]
        ordinary=[row for row in CASES if row[0]!='outfit']+ADDITIONAL_CASES
        for i,(group,question,raw_labels) in enumerate(ordinary,1):
            labels={field:raw_labels.get(field) for field in ('category','budget','color','size','material','in_stock')}
            if labels['in_stock'] is None:labels['in_stock']=True
            labels['style']=None
            labels['soft_intent']=has_soft_intent(question)
            relevant=eligible(conn,labels)
            if not relevant:
                conn.close()
                raise SystemExit(f'Nhãn độc lập không có kết quả ở case {i}: {labels!r}; cần người rà soát.')
            samples.append({'id':f'retrieval-v2-{i:03d}','group':group,'question':question,'labels':labels,'relevant_ids':relevant,'reviewed_by':None})
        offset=len(samples)
        for j,(question,base_id,complements,same_style) in enumerate(OUTFIT_CASES,1):
            base=conn.execute('SELECT name,style FROM products WHERE id=?',(base_id,)).fetchone()
            labels={'category':None,'budget':None,'color':None,'size':None,'material':None,'in_stock':True,
                    'base_product_id':base_id,'base_product':base['name'],'complement_categories':complements,
                    'style':base['style'] if same_style else None,
                    'soft_intent':has_soft_intent(question)}
            relevant=eligible(conn,labels,base_product_id=base_id)
            if not relevant:
                conn.close();raise SystemExit(f'Nhãn outfit không có kết quả: {question}; {labels!r}')
            samples.append({'id':f'retrieval-v2-{offset+j:03d}','group':'outfit','question':question,'labels':labels,'base_product_id':base_id,'relevant_ids':relevant,'reviewed_by':None})
        conn.close()
    out=ROOT/'evaluation/data/retrieval_set_v2.jsonl';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in samples),encoding='utf-8')
    metadata={'generated_by':'Codex','reviewed':False,'sample_count':len(samples),'seed_catalog_hash':seed_hash,'retrieval_set_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'random_seed':0,'label_origin':'Fixed, manually authored labels in build_retrieval_set_v2.py; SQL only derives relevant_ids and does not use system extraction.','availability_scope':'published products with at least one in-stock variant; default rules retriever is in-stock only.','fields':['category','budget','color','size','material','in_stock','style','soft_intent'],'outfit_complement_rules':{'shirt':['pants','skirts'],'pants':['shirts'],'jacket':['shirts','pants'],'dress':['jackets'],'different_category_only':True,'available_only':True,'style_constraint':'Exact products.style match only for records with a non-null labels.style; otherwise style is soft intent.'},'soft_intent_terms':list(SOFT_INTENT_TERMS),'soft_intent_rule':'Occasion/style phrases are flagged soft_intent and excluded from hard retrieval relevance unless labels.style is explicitly populated.'}
    out.with_suffix('.metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(metadata,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
