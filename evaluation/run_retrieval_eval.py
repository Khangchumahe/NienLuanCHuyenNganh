"""Evaluate raw-question rules retrieval against independent SQL labels (offline)."""
import argparse,csv,hashlib,json,os,random,re,sqlite3,sys,tempfile
from collections import defaultdict
from contextlib import ExitStack, closing
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db


def score(ranked,relevant,k):
    rel=set(relevant);top=ranked[:k];hits=sum(item in rel for item in top)
    rr=next((1/(i+1) for i,item in enumerate(top) if item in rel),0.0)
    dcg=sum(1/(__import__('math').log2(i+2)) for i,item in enumerate(top) if item in rel)
    ideal=sum(1/(__import__('math').log2(i+2)) for i in range(min(len(rel),k)))
    return {'hit_rate':float(hits>0),'mrr':rr,'precision':hits/k if k else 0.0,
            'recall':hits/len(rel) if rel else 0.0,'ndcg':dcg/ideal if ideal else 0.0}


def bootstrap_ci(values,seed=0,replicates=2000):
    if not values:return {'low':None,'high':None}
    rng=random.Random(seed);n=len(values)
    means=sorted(sum(rng.choices(values,k=n))/n for _ in range(replicates))
    return {'low':means[int(.025*replicates)],'high':means[min(replicates-1,int(.975*replicates))]}


def wilson_ci(successes,n,z=1.959963984540054):
    if not n:return {'low':None,'high':None}
    p=successes/n;den=1+z*z/n;center=(p+z*z/(2*n))/den
    half=z*((p*(1-p)/n+z*z/(4*n*n))**0.5)/den
    low=0.0 if successes<=0 else max(0.0,center-half)
    high=1.0 if successes>=n else min(1.0,center+half)
    return {'low':low,'high':high}


def paired_bootstrap_ci(differences,seed=0,replicates=2000):
    if not differences:return {'low':None,'high':None}
    rng=random.Random(seed);n=len(differences)
    means=sorted(sum(differences[i] for i in rng.choices(range(n),k=n))/n for _ in range(replicates))
    return {'low':means[int(.025*replicates)],'high':means[min(replicates-1,int(.975*replicates))]}


def normalize(value):
    from services.rag_rules import fold,normalize_size
    if value is None:return None
    if isinstance(value,(int,float)):return float(value)
    if isinstance(value,str) and value.upper() in {'S','M','L','XL','XXL','3XL','4XL','5XL','6XL','XS'}:return normalize_size(value)
    return fold(value).strip()


def extraction(question):
    from services.rag_rules import detect_category_hint,detect_gender,query_constraints,requested_fabrics
    c=query_constraints(question)
    category=detect_category_hint(question)
    gender=detect_gender(question)
    if category in ('áo','quần','sơ mi') and gender:category=f'{category} {gender}'
    return {'category':category,'budget':c['max_price'],'color':c['color'] or None,
            'size':c['size'] or None,'material':requested_fabrics(question) or None}


def compare_field(expected,actual):
    if expected is None or expected==[]:
        return 'extra' if actual not in (None,[]) else 'correct'
    if actual in (None,[]):return 'missing'
    left=sorted(normalize(v) for v in (expected if isinstance(expected,list) else [expected]))
    right=sorted(normalize(v) for v in (actual if isinstance(actual,list) else [actual]))
    return 'correct' if left==right else 'wrong'


def keyword_baseline(conn,question,limit,accent_insensitive=False):
    from services.rag_rules import fold
    stop={'mình','cho','shop','tìm','giúp','với','nhé','nào','có','mẫu','áo','quần','size','màu','còn','hàng','dưới','tối','đa','giá','là','một','này','để','phối','đi','làm','mặc','xin','xem','muốn','hãy','tôi','cần','theo','không','hay','và','hoặc'}
    terms=[]
    for token in re.findall(r'[^\W_]+',question.casefold(),flags=re.UNICODE):
        token=token.strip()
        if len(token)>1 and token not in stop and token not in terms:terms.append(token)
    terms=terms[:12]
    if not terms:return []
    fields=['p.name','c.name','p.material','p.style']
    if accent_insensitive:fields=['fold_vn('+field+')' for field in fields];terms=[fold(t) for t in terms]
    scores=[];params=[]
    for term in terms:
        scores.append('('+' + '.join('CASE WHEN '+field+' LIKE ? THEN 1 ELSE 0 END' for field in fields)+')')
        params.extend(['%'+term+'%']*len(fields))
    text_fields=' OR '.join(field+' LIKE ?' for _term in terms for field in fields)
    params += ['%'+term+'%' for term in terms for _ in fields]
    sql='SELECT p.id, '+' + '.join(scores)+' AS score FROM products p JOIN categories c ON c.id=p.category_id WHERE p.is_published=1 AND ('+text_fields+') ORDER BY score DESC,p.id LIMIT ?'
    rows=conn.execute(sql,params+[limit]).fetchall()
    return [row['id'] for row in rows]


def _mean_ci(values,metric):
    mean=sum(values)/len(values) if values else None
    if metric.startswith('hit@'):
        return {'mean':mean,'N':len(values),'wilson_95pct':wilson_ci(sum(values),len(values))}
    return {'mean':mean,'N':len(values),'bootstrap_95pct':bootstrap_ci(values)}


def decision_metrics(rows):
    answered = [row for row in rows if row['actual_action'] == 'answer']
    decided = [row for row in rows if row['expected_action'] != 'undecided']
    expected_clarify = [r for r in decided if r['expected_action'] == 'clarify']
    actual_clarify = [r for r in decided if r['actual_action'] == 'clarify']
    precision, recall = [], []
    strict_precision, strict_recall = [], []
    for row in answered:
        ranked = set(row['system_ranked_ids'])
        relevant = set(row['relevant_ids'])
        strict = set(row['strict_relevant_ids'])
        precision.append(len(ranked & relevant) / len(ranked))
        strict_precision.append(len(ranked & strict) / len(ranked))
        if relevant:
            recall.append(len(ranked & relevant) / len(relevant))
        if strict:
            strict_recall.append(len(ranked & strict) / len(strict))
    return {
        'N': len(rows), 'answered': len(answered),
        'coverage': _mean_ci([float(row['actual_action'] == 'answer') for row in rows], 'hit@coverage'),
        'answered_precision': _mean_ci(precision, 'precision'),
        'answered_recall': _mean_ci(recall, 'recall'),
        'answered_strict_precision': _mean_ci(strict_precision, 'precision'),
        'answered_strict_recall': _mean_ci(strict_recall, 'recall'),
        'clarification': {
            'N_decided': len(decided),
            'correct': sum(r['actual_action'] == r['expected_action'] == 'clarify' for r in decided),
            'extra': sum(r['actual_action'] == 'clarify' != r['expected_action'] for r in decided),
            'missing': sum(r['expected_action'] == 'clarify' != r['actual_action'] for r in decided),
        },
        'clarification_precision': _mean_ci([float(r['expected_action']=='clarify') for r in actual_clarify], 'hit@clarification'),
        'clarification_recall': _mean_ci([float(r['actual_action']=='clarify') for r in expected_clarify], 'hit@clarification'),
        'action_accuracy': _mean_ci([float(r['actual_action']==r['expected_action']) for r in decided], 'hit@action'),
        'action_correct': sum(r['actual_action'] == r['expected_action'] for r in decided),
        'undecided': [r['id'] for r in rows if r['expected_action'] == 'undecided'],
    }


def main():
    require_explicit_temp_db()
    p=argparse.ArgumentParser();p.add_argument('--golden-set',default=str(ROOT/'evaluation/data/retrieval_set_v4.jsonl'));p.add_argument('--k',type=int,default=3);p.add_argument('--llama-index',action='store_true');a=p.parse_args()
    if a.k<1:raise SystemExit('--k phải từ 1 trở lên')
    golden=Path(a.golden_set);samples=[json.loads(x) for x in golden.read_text(encoding='utf-8').splitlines() if x.strip()]
    if len(samples)<60:raise SystemExit(f'Bộ retrieval cần ít nhất 60 mẫu, nhận {len(samples)}.')
    version='v4' if golden.stem=='retrieval_set_v4' else 'v3' if any('expected_action' in s for s in samples) else 'v2'
    evaluate_retrieval(samples, golden, cutoff=a.k, llama_index=a.llama_index, output_prefix=f'retrieval_{version}')


def evaluate_retrieval(samples, golden, *, cutoff=3, llama_index=False, output_prefix='retrieval_v3',
                       output_dir=None, derive_references=False, extra_metadata=None):
    from seed_products import seed_catalog
    from evaluation.build_retrieval_set_v2 import eligible
    from evaluation.build_retrieval_set_v3 import eligible as eligible_v3
    from services.agentic_tools import db_search_products_from_rules, db_suggest_outfit, outfit_request_tail
    from services.rag_rules import fold
    rows=[];group_values=defaultdict(list);constraint_counts=defaultdict(lambda:defaultdict(int));seed_hash=None
    with tempfile.TemporaryDirectory(prefix='aura-retrieval-eval-') as tmp, ExitStack() as resources:
        db=Path(tmp)/'seed.sqlite';os.environ['AURA_DB_PATH']=str(db)
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database import db as dbmod
        dbmod.DB_PATH=str(db)
        conn=resources.enter_context(closing(dbmod.get_db_connection()))
        seed_data=[tuple(r) for r in conn.execute('SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.is_published,v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id')]
        seed_hash=hashlib.sha256(json.dumps(seed_data,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        for sample in samples:
            labels=sample['labels'];relevant=sorted(sample.get('relevant_ids',[]))
            modern='expected_action' in sample
            strict=sorted(sample.get('strict_relevant_ids',relevant))
            if modern and sample['expected_action']=='clarify':
                sql_relevant=[]
            elif modern:
                sql_relevant=eligible_v3(conn,labels,sample.get('base_product_id'))
                sql_strict=eligible_v3(conn,labels,sample.get('base_product_id'),strict=True)
                if derive_references:
                    relevant,strict=sql_relevant,sql_strict
                elif strict!=sql_strict:
                    raise SystemExit(f"Nhãn strict_relevant_ids không khớp SQL: {sample['id']}")
            else:
                sql_relevant=eligible(conn,labels,base_product_id=sample.get('base_product_id'))
            if relevant!=sql_relevant:raise SystemExit(f"Nhãn relevant_ids không khớp SQL độc lập: {sample['id']}")
            field_results={}
            if sample['group']!='outfit':
                extracted=extraction(sample['question'])
                for field in ('category','budget','color','size','material'):
                    actual=extracted[field];expected=labels.get(field)
                    status=compare_field(expected,actual);field_results[field]={'expected':expected,'extracted':actual,'status':status}
                    constraint_counts[(sample['group'],field)][status]+=1
            companion_hits=None; style_hits=None
            if sample['group']=='outfit' and labels.get('base_product'):
                outfit=db_suggest_outfit(labels['base_product'],companion_request=outfit_request_tail(sample['question']));ranked=[int(product['id']) for product in outfit.get('products',[])];system={'status':'OK' if ranked else 'NO_MATCH'};system_limit=3
                if modern:
                    type_ids=eligible_v3(conn,{**labels,'style':None},sample['base_product_id'])
                    companion_hits=sum(pid in type_ids for pid in ranked)
                    if labels.get('style'):
                        style_hits=sum(p.get('style')==labels['style'] for p in outfit['products'])
            elif sample['group']=='outfit' and sample.get('base_product_id') is not None:
                system={'status':'NO_MATCH'};ranked=[];system_limit=3
            else:
                system_limit=cutoff
                system=db_search_products_from_rules(sample['question'],limit=system_limit)
                ranked=[p['id'] for p in system.get('products',[])]
            simple=keyword_baseline(conn,sample['question'],system_limit,False)
            folded=keyword_baseline(conn,sample['question'],system_limit,True)
            production_limit=3
            r_count=len(relevant);s5=score(ranked,relevant,5);s10=score(ranked,relevant,10);sr=score(ranked,relevant,r_count)
            b1_5=score(simple,relevant,5);b1_10=score(simple,relevant,10);b1r=score(simple,relevant,r_count)
            b2_5=score(folded,relevant,5);b2_10=score(folded,relevant,10);b2r=score(folded,relevant,r_count)
            score_sets={
              'system':{'hit@5':s5['hit_rate'],'hit@10':s10['hit_rate'],'mrr':s5['mrr'],'ndcg':s5['ndcg'],'recall@5':s5['recall'],'recall@10':s10['recall'],'precision@5':s5['precision'],'r_precision':sr['precision']},
              'baseline_like':{'hit@5':b1_5['hit_rate'],'hit@10':b1_10['hit_rate'],'mrr':b1_5['mrr'],'ndcg':b1_5['ndcg'],'recall@5':b1_5['recall'],'recall@10':b1_10['recall'],'precision@5':b1_5['precision'],'r_precision':b1r['precision']},
              'baseline_folded_like':{'hit@5':b2_5['hit_rate'],'hit@10':b2_10['hit_rate'],'mrr':b2_5['mrr'],'ndcg':b2_5['ndcg'],'recall@5':b2_5['recall'],'recall@10':b2_10['recall'],'precision@5':b2_5['precision'],'r_precision':b2r['precision']}}
            item={'id':sample['id'],'group':sample['group'],'question':sample['question'],'labels':labels,'relevant_ids':relevant,
                  'system_status':system.get('status'),'system_ranked_ids':ranked,'baseline_like_ids':simple,'baseline_folded_like_ids':folded,'system_result_limit':system_limit,
                  'relevant_count':r_count,'recall_ceiling':min(system_limit,r_count)/r_count if r_count else None,
                  'production_default_limit':production_limit,'production_default_recall_ceiling':min(production_limit,r_count)/r_count if r_count else None,'distinguishing_set':r_count<=15,
                  'strict_relevant_ids':strict,'expected_action':sample.get('expected_action','undecided'),
                  'actual_action':'answer' if ranked else 'clarify' if system.get('status')=='CLARIFY' else 'no_match',
                  'action_reason':sample.get('action_reason'),'companion_type_hits':companion_hits,'outfit_style_hits':style_hits,
                  'base_product_id':sample.get('base_product_id'),
                  'soft_intent':bool(labels.get('soft_intent')),'constraint_extraction':field_results,'scores':score_sets}
            rows.append(item)
            subset='outfit' if sample['group']=='outfit' else 'distinguishing' if r_count<=15 else 'broad'
            scopes_for_row=('outfit',) if sample['group']=='outfit' else ('all',subset,sample['group'])
            for scope in scopes_for_row:
                for system_name,metrics in score_sets.items():
                    if relevant:
                        for metric,value in metrics.items():group_values[(scope,system_name,metric)].append(value)
            item['paired_differences']={}
            for baseline_name in ('baseline_like','baseline_folded_like'):
                item['paired_differences'][baseline_name]={m:score_sets['system'][m]-score_sets[baseline_name][m] for m in ('recall@5','recall@10','precision@5','r_precision','mrr','ndcg')}
        conn.close()
    groups={}
    for (scope,system_name,metric),values in group_values.items():groups.setdefault(scope,{}).setdefault(system_name,{})[metric]=_mean_ci(values,metric)
    paired={}
    scopes=('all','distinguishing','broad',*sorted({r['group'] for r in rows}))
    for scope in scopes:
        subset=[r for r in rows if (scope=='all' and r['group']!='outfit') or (scope=='distinguishing' and r['group']!='outfit' and r['distinguishing_set']) or (scope=='broad' and r['group']!='outfit' and not r['distinguishing_set']) or r['group']==scope]
        paired[scope]={}
        for baseline_name in ('baseline_like','baseline_folded_like'):
            paired[scope][baseline_name]={}
            for metric in ('recall@5','recall@10','precision@5','r_precision','mrr','ndcg'):
                diffs=[r['paired_differences'][baseline_name][metric] for r in subset if r['relevant_ids']]
                ci=paired_bootstrap_ci(diffs,seed=0)
                paired[scope][baseline_name][metric]={'mean_difference':sum(diffs)/len(diffs) if diffs else None,'N':len(diffs),'paired_bootstrap_95pct':ci,'conclusion':'CHƯA ĐO' if not diffs else 'chưa chứng minh khác biệt' if ci['low']<=0<=ci['high'] else 'CI không chứa 0'}
    extraction_report={}
    for (group,field),counts in constraint_counts.items():
        n=sum(counts.values());counts={status:counts.get(status,0) for status in ('correct','wrong','missing','extra')}
        extraction_report.setdefault(group,{})[field]={'N':n,**counts,'accuracy':counts['correct']/n if n else None,'wilson_95pct':wilson_ci(counts['correct'],n)}
    totals={field:{status:sum(extraction_report[group][field][status] for group in extraction_report)
                   for status in ('correct','wrong','missing','extra')} for field in ('category','budget','color','size','material')}
    for field,counts in totals.items():
        counts['N']=sum(counts.values());counts['accuracy']=counts['correct']/counts['N'] if counts['N'] else None;counts['wilson_95pct']=wilson_ci(counts['correct'],counts['N'])
    extraction_report['overall']=totals
    soft_intent_summary={}
    for scope in sorted({r['group'] for r in rows}):
        subset=[r for r in rows if r['group']==scope]
        soft_intent_summary[scope]={'N':len(subset),'soft_intent_true':sum(r['soft_intent'] for r in subset),'soft_intent_false':sum(not r['soft_intent'] for r in subset),'explicit_style_constraints':sum(bool(r['labels'].get('style')) for r in subset)}
    llama_status='CHƯA ĐO'
    if llama_index:
        from evaluation.llama_retriever import evaluate_rankings
        llama_status=evaluate_rankings({r['id']:r['system_ranked_ids'] for r in rows},
                                       {r['id']:r['relevant_ids'] for r in rows})
    recall_ceiling_summary={scope:_mean_ci([v for v in values if v is not None],'recall') for scope,values in {
        'all_non_outfit':[r['recall_ceiling'] for r in rows if r['group']!='outfit'],
        'distinguishing':[r['recall_ceiling'] for r in rows if r['group']!='outfit' and r['distinguishing_set']],
        'broad':[r['recall_ceiling'] for r in rows if r['group']!='outfit' and not r['distinguishing_set']],
        'outfit':[r['recall_ceiling'] for r in rows if r['group']=='outfit'],
        'production_default_all_non_outfit':[r['production_default_recall_ceiling'] for r in rows if r['group']!='outfit'],
        'production_default_distinguishing':[r['production_default_recall_ceiling'] for r in rows if r['group']!='outfit' and r['distinguishing_set']],
        'production_default_broad':[r['production_default_recall_ceiling'] for r in rows if r['group']!='outfit' and not r['distinguishing_set']],
        'production_default_outfit':[r['production_default_recall_ceiling'] for r in rows if r['group']=='outfit']}.items()}
    golden_hash=(extra_metadata or {}).get('golden_set_sha256') or hashlib.sha256(golden.read_bytes()).hexdigest()
    metadata={'command':f'python evaluation/run_retrieval_eval.py --golden-set {golden.as_posix()} --k {cutoff}' + (' --llama-index' if llama_index else ''),
      'run_at_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version.split()[0],'sample_count':len(rows),'random_seed':0,'bootstrap_replicates':2000,
      'seed_catalog_hash':seed_hash,'golden_set_sha256':golden_hash,
      'input_mode':'raw Vietnamese question through query_constraints/detect_category_hint/requested_fabrics in services.rag_rules, then db_search_products_from_rules and its shared db_search_products core; no LLM',
      'label_source':'Authored labels; versioned SQL independently derives relevant_ids; evaluator verifies SQL labels before scoring.',
      'retrieval_cutoff':'Primary: coverage, precision and recall over the full returned list conditional on answering, and clarification decisions. Hit, MRR and nDCG include misses on nonempty references and reflect coverage. R<=15 vs R>15. Empty references exclude recall/ranking scores.',
      'production_limits':'Chat search and outfit show up to 3 product cards. Evaluator defaults to 3 for all rankings, and can override search via --k. Card ID is the representative ID. Per-query recall ceiling min(limit,R)/R for R>0.',
      'outfit_method':'db_suggest_outfit(base_product, companion_request=raw question tail); known base supplied by the dataset. Relevant IDs independently derived from SQL.',
      'soft_intent_method':'Occasion/style labels soft_intent=true are not hard retrieval constraints and are excluded from relevance SQL; style exact match is only used on explicitly labeled outfit samples.',
      'baseline_definitions':'LIKE uses raw text terms without rule extraction; folded LIKE uses same terms with SQLite fold_vn accent normalization. Neither applies structured constraints.',
      'llama_index_adapter':llama_status}
    metadata.update(extra_metadata or {})
    buckets = {'search':[r for r in rows if r['group'] not in {'outfit','decision'}],
               'outfit':[r for r in rows if r['group']=='outfit'],
               'decision':[r for r in rows if r['group']=='decision']}
    outfit_rows = [r for r in buckets['outfit'] if r['system_ranked_ids'] and r['companion_type_hits'] is not None]
    style_rows = [r for r in outfit_rows if r['outfit_style_hits'] is not None]
    from itertools import combinations
    overlaps = []
    for left,right in combinations(outfit_rows,2):
        if left['base_product_id'] != right['base_product_id']:
            a_ids,b_ids = set(left['system_ranked_ids']),set(right['system_ranked_ids'])
            overlaps.append(len(a_ids & b_ids)/len(a_ids | b_ids))
    outfit_metrics = {'companion_type_precision':_mean_ci([r['companion_type_hits']/len(r['system_ranked_ids']) for r in outfit_rows],'precision'),
                      'requested_style_precision':_mean_ci([r['outfit_style_hits']/len(r['system_ranked_ids']) for r in style_rows],'precision'),
                      'mean_pairwise_jaccard':sum(overlaps)/len(overlaps) if overlaps else None,'N_pairs':len(overlaps)}
    payload={'metadata':metadata,'three_layers':{k:decision_metrics(v) for k,v in {'all':rows,**buckets}.items()},
             'outfit_metrics':outfit_metrics,'stratified_metrics':groups,'paired_baseline_comparisons':paired,'recall_ceiling_summary':recall_ceiling_summary,'soft_intent_summary':soft_intent_summary,'constraint_extraction':extraction_report,'records':rows}
    out=output_dir or ROOT/'evaluation/results';out.mkdir(parents=True,exist_ok=True);stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    jf=out/f'{output_prefix}_{stamp}.json';jf.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cf=out/f'{output_prefix}_{stamp}.csv';fields=sorted({key for row in rows for key in row})
    with cf.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for r in rows:
            writer.writerow({key:json.dumps(value,ensure_ascii=False) if isinstance(value,(dict,list)) else value for key,value in r.items()})
    print(json.dumps({'json':str(jf),'csv':str(cf),'three_layers':payload['three_layers'],'outfit_metrics':outfit_metrics},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
