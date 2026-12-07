"""Extend v3 with explicitly labeled development cases for clarification."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.build_retrieval_set_v3 import eligible
from evaluation.safety import require_explicit_temp_db

AMBIGUOUS = [
    ('Shop ơi tư vấn phối đồ cho mình được không?', 'Thiếu món gốc hoặc dịp mặc.'),
    ('Có gì phối cùng cái quần đó không ạ?', 'Thiếu tên quần trong lượt độc lập.'),
    ('Tìm giúp mình mẫu giống cái hôm trước.', 'Thiếu sản phẩm được tham chiếu.'),
    ('Còn size M của cái này không shop?', 'Thiếu tên sản phẩm để tra tồn kho.'),
    ('Cái nào mặc vừa mình vậy?', 'Thiếu mẫu và thông tin chọn size.'),
    ('Gửi mình cái màu kia nhé.', 'Chưa biết màu hay mẫu được tham chiếu.'),
    ('Mẫu bên trái giá bao nhiêu?', 'Thiếu ảnh hoặc tên mẫu.'),
    ('Có chất vải như chiếc đó không?', 'Thiếu món dùng để đối chiếu chất liệu.'),
    ('Áo mình vừa xem mặc với món nào hợp?', 'Thiếu tên áo đã xem.'),
    ('Trong hai mẫu thì mẫu nào ngắn hơn?', 'Thiếu tên hai mẫu.'),
    ('Cái áo kia có bị hết màu mình chọn không?', 'Thiếu tên và màu biến thể.'),
    ('Có quần giống chiếc bạn định nói lúc nãy không?', 'Thiếu mẫu cần đối chiếu.'),
    ('Mặc thế này nên đổi sang size gì?', 'Thiếu số đo hoặc size/mẫu hiện tại.'),
    ('Cho xem cái vừa tiền hơn nữa với.', 'Thiếu mẫu hoặc ngân sách tham chiếu.'),
    ('Phối cùng chiếc váy mình có sẵn đi shop.', 'Thiếu mô tả chiếc váy.'),
    ('Cái đó làm bằng vải gì vậy ạ?', 'Thiếu sản phẩm tham chiếu.'),
    ('Mẫu nào trong ảnh còn hàng?', 'Lượt độc lập không có ảnh.'),
    ('Cho mình đúng màu lần trước đã hỏi ấy.', 'Thiếu màu và tên mẫu.'),
    ('Mẫu này có bản dài hơn không?', 'Thiếu tên sản phẩm hoặc chiều dài mong muốn.'),
    ('Cái áo đó có màu nào hợp với bộ mình đang mặc?', 'Thiếu áo và thông tin về bộ đồ.'),
]

ANSWERABLE = [
    ('Cho em xem sơ mi nam trắng size M nha', {'category':'sơ mi nam','subtype':'so_mi','color':'trắng','size':'M'}),
    ('Mình tìm áo thun nam đen size L', {'category':'áo nam','subtype':'ao_thun','color':'đen','size':'L'}),
    ('Shop có quần jeans nam màu be size S không ạ?', {'category':'quần nam','subtype':'quan_jeans','material':'denim','color':'be','size':'S'}),
    ('Mình muốn xem đầm nâu size XL', {'category':'đầm & váy','subtype':'dam','color':'nâu','size':'XL'}),
    ('Cho chị xem chân váy trắng size M', {'category':'đầm & váy','subtype':'chan_vay','color':'trắng','size':'M'}),
    ('Áo blouse nữ màu be cỡ size L còn không?', {'category':'áo nữ','subtype':'blouse','color':'be','size':'L'}),
    ('Áo polo nam màu đen size M có mẫu nào shop?', {'category':'áo nam','subtype':'polo','color':'đen','size':'M'}),
    ('Mình muốn áo cardigan trắng size M', {'category':'áo khoác','subtype':'cardigan','color':'trắng','size':'M'}),
    ('Cho em áo blazer màu nâu size S nhé', {'category':'áo khoác','subtype':'blazer','color':'nâu','size':'S'}),
    ('Có quần short nam màu be size XL ko ạ', {'category':'quần nam','subtype':'quan_short','color':'be','size':'XL'}),
    ('Quần short nữ đen size M dưới 400k nha shop', {'category':'quần nữ','subtype':'quan_short','color':'đen','size':'M','budget':400000,'budget_mode':'under'}),
    ('Sơ mi nữ tối đa 450k, màu trắng size S', {'category':'sơ mi nữ','subtype':'so_mi','color':'trắng','size':'S','budget':450000,'budget_mode':'cap'}),
    ('Xem hộ mình áo khoác nylon đen size L', {'category':'áo khoác','material':'nylon','color':'đen','size':'L'}),
    ('Cho xin quần jean nữ denim trắng size L', {'category':'quần nữ','subtype':'quan_jeans','material':'denim','color':'trắng','size':'L'}),
    ('Tìm giúp mình đầm viscose size M màu xanh navy', {'category':'đầm & váy','subtype':'dam','material':'viscose','color':'xanh navy','size':'M'}),
    ('Áo sơ mi nam chất linen, màu be size XL nha', {'category':'sơ mi nam','subtype':'so_mi','material':'linen','color':'be','size':'XL'}),
    ('Cần áo cotton nữ màu nâu size S', {'category':'áo nữ','material':'cotton','color':'nâu','size':'S'}),
    ('ao polo nu mau trang size M shop oi', {'category':'áo nữ','subtype':'polo','color':'trắng','size':'M'}),
    ('Có quần tây nữ màu đen size XL dưới 1 triệu không?', {'category':'quần nữ','subtype':'quan_tay','color':'đen','size':'XL','budget':1000000,'budget_mode':'under'}),
    ('Tìm áo khoác màu xanh navy size L, không quá 900k', {'category':'áo khoác','color':'xanh navy','size':'L','budget':900000,'budget_mode':'cap'}),
]


def build(conn, existing):
    rows = list(existing)
    for i, (question, reason) in enumerate(AMBIGUOUS,1):
        rows.append({'id':f'retrieval-j-clarify-{i:02}','group':'decision','question':question,
                     'labels':{},'expected_action':'clarify','action_reason':reason,
                     'relevant_ids':[],'strict_relevant_ids':[],'author':'Codex','reviewed_by':None})
    for i, (question, labels) in enumerate(ANSWERABLE,1):
        labels = {'in_stock':True,'exact_material':False,**labels}
        relevant = eligible(conn,labels)
        if not relevant:
            raise ValueError(f'Không có ID theo nhãn độc lập cho câu rõ số {i}.')
        rows.append({'id':f'retrieval-j-answer-{i:02}','group':'answerable','question':question,
                     'labels':labels,'expected_action':'answer','action_reason':'Có loại món và biến thể rõ ràng.',
                     'relevant_ids':relevant,'strict_relevant_ids':eligible(conn,labels,strict=True),
                     'author':'Codex','reviewed_by':None})
    return rows


def main():
    require_explicit_temp_db()
    from seed_products import seed_catalog
    source = ROOT/'evaluation/data/retrieval_set_v3.jsonl'
    original = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix='aura-dev-v4-') as tmp:
        db = Path(tmp)/'seed.sqlite'
        os.environ['AURA_DB_PATH'] = str(db)
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database.db import get_db_connection
        with closing(get_db_connection()) as conn:
            rows = build(conn,[json.loads(line) for line in original.decode('utf-8-sig').splitlines()])
    output = source.with_name('retrieval_set_v4.jsonl')
    output.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')
    metadata = {'N':len(rows),'v3_sha256':hashlib.sha256(original).hexdigest(),
                'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'new_clarify':len(AMBIGUOUS),
                'new_answer':len(ANSWERABLE),'new_rows':'Do Codex viết, chưa duyệt.',
                'group_decisions':'Chưa có bảng từ nhóm. Giữ nguyên 11 undecided.',
                'scope':'Tập phát triển, không phải held-out.'}
    output.with_suffix('.metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
