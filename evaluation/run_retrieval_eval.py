"""Deterministic, no-LLM retrieval evaluation against an isolated seed database."""
import argparse, csv, hashlib, json, math, os, random, sqlite3, sys, tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db

def score(ranked, relevant, k):
    rel=set(relevant); top=ranked[:k]; hits=sum(x in rel for x in top)
    rr=next((1/(i+1) for i,x in enumerate(top) if x in rel),0.0)
    dcg=sum((1/math.log2(i+2)) for i,x in enumerate(top) if x in rel)
    ideal=sum(1/math.log2(i+2) for i in range(min(len(rel),k)))
    return {f'hit_rate@{k}':float(hits>0),f'mrr@{k}':rr,f'precision@{k}':hits/k,
            f'recall@{k}':hits/len(rel) if rel else 0.0,f'ndcg@{k}':dcg/ideal if ideal else 0.0}

def bootstrap_ci(values, seed=0, replicates=2000):
    if not values:
        return {'low': None, 'high': None}
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(replicates))
    return {'low': means[int(0.025 * replicates)], 'high': means[min(replicates - 1, int(0.975 * replicates))]}

def main():
    require_explicit_temp_db()
    p=argparse.ArgumentParser();p.add_argument('--golden-set',default=str(ROOT/'evaluation/data/golden_set.jsonl'));p.add_argument('--k',type=int,nargs='*',default=[1,3,5]);args=p.parse_args()
    golden=Path(args.golden_set); samples=[json.loads(x) for x in golden.read_text(encoding='utf-8').splitlines() if x.strip()]
    report=[]; all_scores=defaultdict(list); seed_hash=None; llama_status='not available'
    with tempfile.TemporaryDirectory(prefix='aura-retrieval-eval-') as tmp:
        db=Path(tmp)/'seed.sqlite'; os.environ['AURA_DB_PATH']=str(db)
        from seed_products import seed_catalog
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database import db as dbmod
        dbmod.DB_PATH=str(db)
        from services.agentic_tools import db_search_products
        conn=dbmod.get_db_connection()
        seed_rows=[tuple(r) for r in conn.execute('SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.is_published,v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id')]
        seed_hash=hashlib.sha256(json.dumps(seed_rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        for sample in samples:
            spec=sample.get('retrieval') or {}; expected=sample.get('relevant_product_ids', sample.get('expected_product_ids',[]))
            if not spec:
                report.append({'id':sample['id'],'group':sample['group'],'retrieval_applicable':False,'expected_product_ids':expected})
                continue
            result=db_search_products(category=spec.get('category',''),keyword=spec.get('keyword',''),max_price=spec.get('max_price',0),
                size=spec.get('size',''),color=spec.get('color',''),material=spec.get('material',''),occasion=spec.get('occasion',''),limit=5)
            ranked=[]
            for product in result.get('products',[]):
                ranked.extend(product.get('product_ids',[product['id']]))
            ranked=list(dict.fromkeys(ranked))[:5]
            hard_where=['p.is_published=1', 'EXISTS (SELECT 1 FROM product_variants v0 WHERE v0.product_id=p.id AND v0.stock_quantity>0)']
            hard_params=[]
            from services.rag_rules import fold, requested_fabrics
            if spec.get('category'):
                hard_where.append('fold_vn(c.name) LIKE ?');hard_params.append('%'+fold(spec['category'])+'%')
            if spec.get('max_price'):
                hard_where.append('COALESCE(p.discount_price,p.price)<=?');hard_params.append(spec['max_price'])
            for fabric in dict.fromkeys(requested_fabrics(spec.get('material') or spec.get('keyword',''))):
                hard_where.append('has_fabric(p.material,?)');hard_params.append(fabric)
            if spec.get('size') or spec.get('color'):
                variant_where=['v.product_id=p.id','v.stock_quantity>0']
                if spec.get('size'):
                    variant_where.append('normalize_size(v.size)=normalize_size(?)');hard_params.append(spec['size'])
                if spec.get('color'):
                    variant_where.append('instr(fold_vn(v.color),?)>0');hard_params.append(fold(spec['color']))
                hard_where.append('EXISTS (SELECT 1 FROM product_variants v WHERE '+' AND '.join(variant_where)+')')
            term=(spec.get('keyword','').split()[:1] or [spec.get('category','')])[0]
            like='%'+term+'%' if term else '%'
            baseline=conn.execute('''SELECT p.id FROM products p JOIN categories c ON c.id=p.category_id
                WHERE '''+' AND '.join(hard_where)+''' ORDER BY CASE WHEN p.name LIKE ? OR p.material LIKE ? OR p.style LIKE ? OR c.name LIKE ? THEN 0 ELSE 1 END,p.id LIMIT 5''',
                hard_params+[like]*4).fetchall()
            baseline_ids=[r['id'] for r in baseline]
            row={'id':sample['id'],'group':sample['group'],'retrieval_applicable':True,'expected_product_ids':expected,
                 'system_ranked_ids':ranked,'baseline_ranked_ids':baseline_ids,
                 'not_found_correct':bool((not expected and not ranked) or (expected and ranked)),
                 'retriever_missed_nonempty_relevant_set':bool(expected and not ranked)}
            for k in args.k:
                scores=score(ranked,expected,k); row.update(scores)
                base_scores=score(baseline_ids,expected,k);row.update({'baseline_'+key:value for key,value in base_scores.items()})
                for key,value in scores.items(): all_scores[(sample['group'],key)].append(value)
                for key,value in base_scores.items(): all_scores[(sample['group'],'baseline_'+key)].append(value)
            constraints_ok=True
            for product_id in ranked:
                pr=conn.execute('SELECT p.*,c.name category FROM products p JOIN categories c ON c.id=p.category_id WHERE p.id=?',(product_id,)).fetchone()
                checks=[]
                if spec.get('max_price'): checks.append((pr['discount_price'] or pr['price'])<=spec['max_price'])
                checks.extend(bool(conn.execute('SELECT has_fabric(?,?)', (pr['material'], fabric)).fetchone()[0])
                              for fabric in dict.fromkeys(requested_fabrics(spec.get('material') or spec.get('keyword',''))))
                variant=conn.execute("SELECT 1 FROM product_variants WHERE product_id=? AND stock_quantity>0 AND (?=? OR size=?) AND (?=? OR color LIKE ?) LIMIT 1",
                    (product_id,not spec.get('size'),not spec.get('size'),spec.get('size',''),not spec.get('color'),not spec.get('color'),'%'+spec.get('color','')+'%')).fetchone()
                if spec.get('size') or spec.get('color'): checks.append(bool(variant))
                constraints_ok &= all(checks)
            row['hard_constraints_correct']=bool(ranked) and bool(constraints_ok) if expected else not ranked
            report.append(row)
        conn.close()
        try:
            from llama_index.core.indices import BaseRetriever
            from llama_index.core.schema import QueryBundle
            from llama_index.core.evaluation import RetrieverEvaluator
            from llama_index.core.schema import NodeWithScore, TextNode
            lookup={x['question']:x for x in samples}
            class Adapter(BaseRetriever):
                def __init__(self): super().__init__()
                def _retrieve(self, query_bundle):
                    sample=lookup[query_bundle.query_str];spec=sample.get('retrieval') or {}
                    data=db_search_products(category=spec.get('category',''),keyword=spec.get('keyword',''),
                        max_price=spec.get('max_price',0),size=spec.get('size',''),color=spec.get('color',''),
                        material=spec.get('material',''),limit=8)
                    return [NodeWithScore(node=TextNode(id_=str(x['id']),text=x['name'])) for x in data.get('products',[])]
            evaluator=RetrieverEvaluator.from_metric_names(['hit_rate','mrr'],retriever=Adapter())
            comparisons=[]
            for sample in (x for x in samples if x.get('retrieval')):
                li=evaluator.evaluate(sample['question'],[str(i) for i in sample['expected_product_ids']])
                record=next(row for row in report if row['id']==sample['id'])
                expected=score(record['system_ranked_ids'],record['expected_product_ids'],max(1,len(record['system_ranked_ids'])))
                values=li.metric_vals_dict
                comparisons.append({'id':sample['id'],'llama_hit_rate':values.get('hit_rate'),'manual_hit_rate':expected['hit_rate@'+str(max(1,len(record['system_ranked_ids'])))],
                    'llama_mrr':values.get('mrr'),'manual_mrr':expected['mrr@'+str(max(1,len(record['system_ranked_ids'])))]})
            agrees=all(abs((x['llama_hit_rate'] or 0)-x['manual_hit_rate'])<1e-9 and abs((x['llama_mrr'] or 0)-x['manual_mrr'])<1e-9 for x in comparisons)
            llama_status='available; self-check '+('matched' if agrees else 'DIFFERS')
        except Exception as exc:
            comparisons=[];llama_status='unavailable: '+type(exc).__name__
        sums={}
        for (group,metric),values in all_scores.items():
            sums.setdefault(group,{})[metric]={'mean':sum(values)/len(values),'N':len(values),'bootstrap_95pct':bootstrap_ci(values)}
        for group in sums:
            group_rows=[r for r in report if r.get('group')==group and r.get('retrieval_applicable')]
            for metric in ('hard_constraints_correct','not_found_correct'):
                values=[float(r.get(metric,False)) for r in group_rows]
                if values:
                    sums[group][metric]={'mean':sum(values)/len(values),'N':len(values),'bootstrap_95pct':bootstrap_ci(values)}
        meta={'command':f'python evaluation/run_retrieval_eval.py --golden-set {golden.as_posix()} --k '+ ' '.join(map(str,args.k)),'run_at_utc':datetime.now(timezone.utc).isoformat(),
              'python':sys.version.split()[0],'ragas':'0.2.15 (not used)','llama-index-core':'0.12.52 (optional adapter)',
              'seed_catalog_hash':seed_hash,'golden_set_sha256':hashlib.sha256(golden.read_bytes()).hexdigest(),
              'sample_count':len(samples),'retrieval_sample_count':sum(x['retrieval_applicable'] for x in report),
              'retrieval_path':'services.agentic_tools.db_search_products: production chat routes product search through verified SQL tools; RAGEngine is used primarily for the direct/local path',
              'llama_index_adapter':llama_status,'random_seed':0}
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S'); out=ROOT/'evaluation/results';out.mkdir(parents=True,exist_ok=True)
        payload={'metadata':meta,'group_means':sums,'llama_index_comparison':comparisons,'records':report}
        (out/f'retrieval_{stamp}.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        fields=sorted({k for row in report for k in row})
        with (out/f'retrieval_{stamp}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(report)
        print(json.dumps({'metadata':meta,'group_means':sums,'json':str(out/f'retrieval_{stamp}.json'),'csv':str(out/f'retrieval_{stamp}.csv')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
