"""Validate labels against references, without running retrieval or a model."""
from collections import Counter
import json
import re
import unicodedata

from evaluation.build_retrieval_set_v3 import eligible
from evaluation.seed_catalog_view import seed_catalog_rows


def folded(text):
    decomposed=unicodedata.normalize('NFKD',text.casefold()).replace('đ','d')
    return ''.join(c for c in decomposed if not unicodedata.combining(c))


def tokens(question):
    text=folded(question)
    scales={'xi':100000,'lit':100000,'cu':1000000,'chai':1000000,
            'trieu':1000000,'tr':1000000,'nghin':1000,'ngan':1000,'k':1000}

    def amount(match):
        try:
            return str(round(float(match[1].replace(',','.'))*scales[match[2]]))
        except OverflowError:
            return match[0]

    text=re.sub(r'\b(\d+(?:[.,]\d+)?)\s*(xi|lit|cu|chai|trieu|tr|nghin|ngan|k)\b',amount,text)
    text=re.sub(r'\b\d{1,3}(?:[.,]\d{3})+\b',lambda m:re.sub(r'[.,]','',m[0]),text)
    return set(re.findall(r'[^\W_]+',text))-{'shop','a','nhe','nha','ko','k','hong','voi','oi'}


SIGNATURE=('category','subtype','color','size','material','budget','base_product_id')


def label_signature(row):
    labels=row.get('labels')
    if not isinstance(labels,dict):
        return None
    values=[]
    for field in SIGNATURE:
        value=labels.get(field)
        if field=='base_product_id' and value is None:
            value=row.get(field)
        if isinstance(value,str):
            value=folded(value.strip())
        elif isinstance(value,list) and all(isinstance(s,str) for s in value):
            value=tuple(sorted(folded(s.strip()) for s in value))
        elif isinstance(value,(list,dict)):
            return None
        values.append(value)
    return tuple(values) if any(v is not None for v in values) else None


def placeholder_author(author):
    if not isinstance(author,str) or not author.strip():
        return True
    key=folded(author.strip())
    return bool(re.fullmatch(r'member_?\d+|author|tbd|placeholder',key)
                or re.search(r'ai|codex|gpt|claude|bot',key))


def reason_ids(reason):
    if not isinstance(reason,str):
        return set()
    ids=set()
    for match in re.finditer(r'\b(?:relevant_ids|product_ids|ids?)\s*[:=#]?\s*\[?(\d+(?:\s*[,;]\s*\d+)*)',reason,re.I):
        ids.update(map(int,re.findall(r'\d+',match[1])))
    return ids


def _typed_labels(labels):
    for field in ('color','size','style','base_product'):
        value=labels.get(field)
        if value is not None and (not isinstance(value,str) or not value.strip()):
            raise ValueError(f'{field} phải là chuỗi có nội dung hoặc null.')
    for field in ('soft_intent','exact_material','in_stock'):
        if field in labels and labels[field] is not None and type(labels[field]) is not bool:
            raise ValueError(f'{field} phải là boolean hoặc null.')
    for field in ('stock_min','stock_max'):
        value=labels.get(field)
        if value is not None and (type(value) is not int or not 0<=value<2**63):
            raise ValueError(f'{field} phải là số nguyên không âm hoặc null.')
    if labels.get('stock_min') is not None and labels.get('stock_max') is not None and labels['stock_min']>labels['stock_max']:
        raise ValueError('stock_min không được lớn hơn stock_max.')
    material=labels.get('material')
    if material is not None:
        parts=material if isinstance(material,list) else [material]
        if not parts or any(not isinstance(part,str) or not part.strip() for part in parts):
            raise ValueError('material phải là chuỗi, danh sách chuỗi có nội dung hoặc null.')


def validate_file(content, development, conn, validate_row, normalize_question):
    """Return normalized rows for a future run and an independent label report."""
    catalog=seed_catalog_rows(conn)
    catalog_subtypes={part for row in catalog for part in row['subtype'].split(', ') if part}
    products={row['product_id']:row['name'] for row in catalog}
    dev=[]
    for source, rows in development:
        for index,row in enumerate(rows,1):
            question=row.get('question')
            if not isinstance(question,str):
                continue
            signature=label_signature(row)
            dev.append((source,row.get('id',index),normalize_question(question),tokens(question),signature))
    author_counts, actions, groups, accents=Counter(),Counter(),Counter(),Counter()
    seen_questions, seen_ids=set(),set()
    report={'samples':[],'pairs':[],'warnings':[],'blocking_errors':[]}
    accepted=[]
    for line_no, line in enumerate(content.splitlines(),1):
        if not line.strip():
            continue
        entry={'line':line_no,'warnings':[],'info':[],'blocking_errors':[]}
        report['samples'].append(entry)
        try:
            raw=json.loads(line)
            if not isinstance(raw,dict):
                raise ValueError('cần một object JSON.')
        except ValueError as error:
            entry['blocking_errors'].append(str(error))
            continue

        entry['id']=raw.get('id',f'heldout-{line_no:04d}')
        missing=sorted({'question','labels','expected_action','author'}-raw.keys())
        if missing:
            entry['blocking_errors'].append('Thiếu khóa: '+', '.join(missing))
        author=raw.get('author')
        if placeholder_author(author):
            entry['warnings'].append('Author rỗng hoặc có dấu hiệu giữ chỗ/tự động.')
        if isinstance(author,str) and author.strip():
            author_counts[folded(author.strip())]+=1
        question=raw.get('question')
        if isinstance(question,str) and question.strip():
            accents['with_accents' if folded(question)!=question.casefold() else 'without_accents']+=1
        if isinstance(raw.get('expected_action'),str):
            actions[raw['expected_action']]+=1
        default_group='decision' if raw.get('expected_action')=='clarify' else 'heldout_search'
        group=raw.get('group',default_group)
        if isinstance(group,str):
            groups[group]+=1
        try:
            candidate=dict(raw)
            labels=raw.get('labels')
            if isinstance(labels,dict):
                entry['label_keys']=sorted(labels)
                _typed_labels(labels)
                labels=dict(labels)
                base=raw.get('base_product_id',labels.get('base_product_id'))
                if type(base) is int and group=='outfit' and not labels.get('base_product') and base in products:
                    labels['base_product']=products[base]
                if labels.get('in_stock') is False:
                    for field in ('stock_min','stock_max'):
                        if labels.get(field) is None:
                            labels[field]=0
                    _typed_labels(labels)
                if labels.get('stock_min') is None:
                    labels.pop('stock_min',None)
                candidate['labels']=labels
            candidate['id']=entry['id']
            row=validate_row(json.dumps(candidate,ensure_ascii=False),[])[0]
        except (ValueError,OverflowError) as error:
            entry['blocking_errors'].append(re.sub(r'^Dòng 1:\s*','',str(error)))
            continue
        labels=row['labels']
        key=normalize_question(row['question'])
        if key in seen_questions or row['id'] in seen_ids:
            entry['blocking_errors'].append('ID hoặc câu hỏi trùng một dòng trước.')
        seen_questions.add(key)
        seen_ids.add(row['id'])
        query_tokens=tokens(row['question'])
        signature=label_signature(row)
        base=row.get('base_product_id')
        for source,dev_id,dev_key,dev_tokens,dev_signature in dev:
            union=query_tokens|dev_tokens
            jaccard=len(query_tokens&dev_tokens)/len(union) if union else 0
            same_signature=signature is not None and signature==dev_signature
            same_base=(row['group']=='outfit' and base is not None and dev_signature is not None
                       and base==dev_signature[-1])
            exact=key==dev_key
            if exact or jaccard>=.6 or same_signature or same_base:
                report['pairs'].append({'heldout_line':line_no,'heldout_id':row['id'],'dev_file':source,
                                        'dev_id':dev_id,'jaccard':round(jaccard,4),'same_signature':same_signature,
                                        'same_base_product':same_base,'exact':exact})
        if any(key==d[2] for d in dev):
            entry['blocking_errors'].append('Câu trùng chính xác sau chuẩn hóa với tập phát triển.')

        action=row['expected_action']
        absent=entry['info'] if action=='no_match' else entry['warnings']
        if base is not None and base not in products:
            absent.append('Món gốc không có trong catalog seed.')
        elif base is not None and labels.get('base_product') and folded(labels['base_product'])!=folded(products[base]):
            entry['warnings'].append('Tên món gốc không khớp với base_product_id.')
        if labels.get('subtype') and labels['subtype'] not in catalog_subtypes:
            absent.append('Subtype có trong schema nhưng không có sản phẩm seed tương ứng.')
        size=labels.get('size')
        if size and not conn.execute('SELECT 1 FROM product_variants WHERE normalize_size(size)=normalize_size(?) LIMIT 1',(size,)).fetchone():
            absent.append('Size không có trong catalog seed.')
        fibers=labels.get('material')
        for fiber in fibers if isinstance(fibers,list) else [fibers] if fibers else []:
            if not conn.execute('SELECT 1 FROM products WHERE is_published=1 AND has_fabric(material,?) LIMIT 1',(fiber,)).fetchone():
                absent.append(f'Chất liệu không có trong catalog seed: {fiber}.')
        references=[] if base is not None and base not in products else eligible(conn,labels,base)
        entry['relevant_ids']=references
        entry['R']=len(references)
        if action=='answer' and not references:
            entry['warnings'].append('expected_action=answer nhưng R=0.')
        if action=='no_match' and references:
            entry['warnings'].append('expected_action=no_match nhưng R>0.')
        if not labels.get('category') and row['group']!='outfit':
            if (action=='clarify' and len(references)<=6) or (action=='answer' and len(references)>6):
                entry['warnings'].append('Kiểm tra quy tắc 7: thiếu category, ngưỡng R=6.')
        hand_ids=reason_ids(raw.get('action_reason'))
        if hand_ids and hand_ids!=set(references):
            entry['warnings'].append('ID viết tay trong action_reason khác relevant_ids SQL.')
        if (action=='no_match' and (labels.get('stock_min') is not None or labels.get('stock_max') is not None or labels.get('in_stock') is False)
                and re.search(r'\b(?:con hang|het hang|co hang|ton kho|con size)\b',folded(question))):
            entry['warnings'].append('Câu hỏi trạng thái tồn kho thường cần câu trả lời, kể cả hết hàng.')
        row['action_reason']=raw.get('action_reason') if isinstance(raw.get('action_reason'),str) else None
        accepted.append(row)

    n=len(report['samples'])
    report['summary']={'N':n,'actions':dict(actions),'groups':dict(groups),'authors':dict(author_counts),
                       'accent_counts':dict(accents),'accent_ratios':{k:accents[k]/sum(accents.values()) if accents else 0
                                                                    for k in ('with_accents','without_accents')}}
    warnings=report['warnings']
    if n<60: warnings.append('Tổng số mẫu dưới 60.')
    if actions['clarify']<15: warnings.append('Số mẫu clarify dưới 15.')
    if actions['no_match']<10: warnings.append('Số mẫu no_match dưới 10.')
    warnings.extend(f'Group {group} có dưới 5 mẫu.' for group,count in groups.items() if count<5)
    warnings.extend(f'Author {author} chiếm hơn 60% mẫu.' for author,count in author_counts.items() if count/n>.6)
    if any(value>.85 for value in report['summary']['accent_ratios'].values()):
        warnings.append('Một loại có dấu/không dấu chiếm hơn 85%.')
    if not n:
        report['blocking_errors'].append('File không có mẫu held-out.')
    report['blocking_errors'].extend(f"Dòng {entry['line']}: {error}" for entry in report['samples'] for error in entry['blocking_errors'])
    return accepted,report
