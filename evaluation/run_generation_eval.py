"""Collect chatbot answers and optionally evaluate them with Ragas/LlamaIndex."""
import argparse,csv,hashlib,json,os,sqlite3,sys,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
from evaluation.eval_utils import (
    estimate_judge_work, is_quota_stop, is_resumable_completed, judge_cache_key,
    load_checkpoint, select_samples, summarize_scores, throttle, write_checkpoint,
)
METRICS=['faithfulness','response_relevancy','context_precision','context_recall','context_entity_recall','noise_sensitivity','llama_faithfulness','llama_relevancy','llama_correctness']

def read_jsonl(path): return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
def digest(value): return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def make_judges(kind):
    if kind=='gemini':
        from langchain_google_genai import ChatGoogleGenerativeAI,GoogleGenerativeAIEmbeddings
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper
        model=os.environ.get('EVAL_GEMINI_MODEL') or os.environ.get('GEMINI_MODEL','gemini-3.5-flash-lite')
        llm=LangchainLLMWrapper(ChatGoogleGenerativeAI(model=model,google_api_key=os.environ['GEMINI_API_KEY'],temperature=0))
        embed_model=os.environ.get('EVAL_EMBEDDING_MODEL') or 'models/gemini-embedding-001'
        embeddings=LangchainEmbeddingsWrapper(GoogleGenerativeAIEmbeddings(model=embed_model,google_api_key=os.environ['GEMINI_API_KEY']))
        from llama_index.llms.google_genai import GoogleGenAI
        llama_llm=GoogleGenAI(model=model,api_key=os.environ['GEMINI_API_KEY'],temperature=0)
        return llm,embeddings,llama_llm,model
    if kind=='ollama':
        from langchain_ollama import ChatOllama,OllamaEmbeddings
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper
        from llama_index.llms.ollama import Ollama
        model=os.environ.get('EVAL_OLLAMA_MODEL')
        if not model: raise SystemExit('Cần EVAL_OLLAMA_MODEL; không in hoặc yêu cầu API key.')
        base=os.environ.get('EVAL_OLLAMA_BASE_URL','http://localhost:11434')
        llm=LangchainLLMWrapper(ChatOllama(model=model,base_url=base,temperature=0))
        embeddings=LangchainEmbeddingsWrapper(OllamaEmbeddings(model=os.environ.get('EVAL_EMBEDDING_MODEL') or model,base_url=base))
        llama_llm=Ollama(model=model,base_url=base,request_timeout=120.0,temperature=0)
        return llm,embeddings,llama_llm,model
    raise ValueError('Judge must be Gemini or Ollama')

def judge_one(row,llm,embeddings,llama_llm,rpm,budget,used):
    from ragas import EvaluationDataset,evaluate
    from ragas.metrics import Faithfulness,ResponseRelevancy,LLMContextPrecisionWithReference,LLMContextRecall,ContextEntityRecall,NoiseSensitivity
    from ragas.run_config import RunConfig
    data=EvaluationDataset.from_list([{'user_input':row['question'],'response':row['response'],
        'retrieved_contexts':row['retrieved_contexts'],'reference':row['reference_answer']}])
    ragas_metrics=[Faithfulness(llm=llm),ResponseRelevancy(llm=llm,embeddings=embeddings),
        LLMContextPrecisionWithReference(llm=llm),LLMContextRecall(llm=llm),
        ContextEntityRecall(llm=llm),NoiseSensitivity(llm=llm)]
    ragas_scores={}
    for metric in ragas_metrics:
        if used[0]>=budget: break
        throttle(rpm)
        scored=evaluate(dataset=data,metrics=[metric],llm=llm,embeddings=embeddings,show_progress=False,raise_exceptions=False,
                        run_config=RunConfig(timeout=60,max_retries=1,max_wait=10))
        values=scored.to_pandas()[metric.name].tolist()
        ragas_scores[metric.name]=float(values[0]) if values and values[0] is not None else None
        used[0]+=1
    from llama_index.core.evaluation import FaithfulnessEvaluator,RelevancyEvaluator,CorrectnessEvaluator
    evs={'llama_faithfulness':FaithfulnessEvaluator(llm=llama_llm),
         'llama_relevancy':RelevancyEvaluator(llm=llama_llm),
         'llama_correctness':CorrectnessEvaluator(llm=llama_llm)}
    li_scores={}
    for name,evaluator in evs.items():
        if used[0]>=budget: break
        throttle(rpm)
        result=evaluator.evaluate(query=row['question'],response=row['response'],contexts=row['retrieved_contexts'],reference=row['reference_answer'])
        li_scores[name]=result.score;used[0]+=1
    return {**ragas_scores,**li_scores}

def main():
    require_explicit_temp_db()
    p=argparse.ArgumentParser();p.add_argument('--golden-set',default=str(ROOT/'evaluation/data/golden_set.jsonl'));p.add_argument('--dry-run',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--sample',type=int);p.add_argument('--max-llm-calls',type=int);p.add_argument('--rpm',type=int,default=10);p.add_argument('--mode',choices=['rules','auto','direct'],default='rules');p.add_argument('--judge',choices=['gemini','ollama','off'],default='off');p.add_argument('--resume',action='store_true');a=p.parse_args()
    samples=select_samples(read_jsonl(a.golden_set),a.sample)
    estimate=estimate_judge_work(samples,len(METRICS),a.max_llm_calls)
    call_budget=estimate['bounded_evaluations']
    out=ROOT/'evaluation/results';out.mkdir(parents=True,exist_ok=True)
    if a.dry_run: print(json.dumps({'mode':'dry-run','samples':len(samples),'judge':a.judge,**estimate},ensure_ascii=False,indent=2));return
    if a.offline and a.judge!='off': raise SystemExit('--offline only runs rules and disables judge calls; use --judge off.')
    if not a.offline and a.judge=='off': raise SystemExit('For judge metrics select --judge gemini or --judge ollama.')
    if not a.offline and a.judge=='gemini' and not os.environ.get('GEMINI_API_KEY'): raise SystemExit('GEMINI_API_KEY is required; its value is never displayed.')
    if a.rpm<1: raise SystemExit('--rpm must be positive')
    if a.offline: os.environ.pop('GEMINI_API_KEY',None);a.mode='rules'
    os.environ.update({'AURA_DB_PATH':str(ROOT/'evaluation/results/ephemeral-placeholder.sqlite'),'DISABLE_ORDER_EXPIRY_SCHEDULER':'1','SECRET_KEY':'offline-evaluation-only'})
    cache_file=out/'judge_cache.json';checkpoint=out/'generation_checkpoint.jsonl'
    cache=json.loads(cache_file.read_text(encoding='utf-8')) if cache_file.exists() else {}
    selected_ids={sample['id'] for sample in samples}
    saved_records=load_checkpoint(checkpoint) if a.resume else []
    used=[0]
    if a.judge!='off': judge_llm,judge_embeddings,llama_llm,judge_model=make_judges(a.judge)
    else: judge_model='off'
    records=[r for r in saved_records if r.get('id') in selected_ids
             and is_resumable_completed(r)
             and r.get('mode')==a.mode and r.get('judge_model')==judge_model]
    done={r['id'] for r in records}
    stop_reason=None
    with tempfile.TemporaryDirectory(prefix='aura-generation-eval-') as tmp:
        db=Path(tmp)/'seed.sqlite';os.environ['AURA_DB_PATH']=str(db)
        from seed_products import seed_catalog
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database import db as dbmod
        dbmod.DB_PATH=str(db)
        from services.agentic_rag import AgenticRAGEngine
        engine=AgenticRAGEngine();seed_conn=sqlite3.connect(db)
        seed_rows=[tuple(x) for x in seed_conn.execute('SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.is_published,v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id')]
        seed_hash=hashlib.sha256(json.dumps(seed_rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        for sample in samples:
            if sample['id'] in done: continue
            start=time.perf_counter();mode=a.mode
            if mode=='rules' or a.offline: answer=engine._chat_with_local(sample['question'],sample.get('history',[]),None)
            elif mode=='auto': answer=engine.chat_with_agent(sample['question'],sample.get('history',[]),None)
            else:
                client=engine.client
                if not client: raise SystemExit('Thiếu Gemini client cho mode direct.')
                response=client.models.generate_content(model=engine.model,contents='Trả lời ngắn bằng tiếng Việt: '+sample['question'])
                answer={'answer':getattr(response,'text','') or '', 'rag_trace':{'generation_mode':'direct_no_rag'},'recommended_products':[]}
            trace=answer.get('rag_trace',{});contexts=list(map(str,trace.get('retrieved_chunks',[])))
            for call in trace.get('tool_calls_executed',[]):
                if isinstance(call,dict) and call.get('result') is not None: contexts.append(json.dumps(call['result'],ensure_ascii=False))
            if not contexts and trace.get('augmented_prompt'): contexts=[str(trace['augmented_prompt'])]
            response=answer.get('answer','');row={'id':sample['id'],'group':sample['group'],'configuration':{'rules':'A_rules_only','auto':'B_auto_agentic','direct':'C_direct_no_rag'}[mode],
                'question':sample['question'],'response':response,'retrieved_contexts':contexts,'reference_answer':sample['reference_answer'],
                'degraded':bool(answer.get('degraded',mode=='rules')),'mode':mode,'judge_model':judge_model,'latency_ms':round((time.perf_counter()-start)*1000,2),
                'prompt_tokens_est':(len(sample['question'])+sum(map(len,contexts)))//4,'completion_tokens_est':len(response)//4,'error':False,'expected_behavior':sample['expected_behavior'],'judge_scores':{}}
            key=judge_cache_key(sample['question'],response,contexts,judge_model)
            row['judge_status']='judge_off' if a.judge=='off' else 'pending'
            if a.judge!='off':
                if key in cache:
                    row['judge_scores']=cache[key];row['judge_status']='cached'
                elif used[0] < call_budget:
                    try:
                        row['judge_scores']=judge_one(row,judge_llm,judge_embeddings,llama_llm,a.rpm,call_budget,used);cache[key]=row['judge_scores']
                        cache_tmp=cache_file.with_name(cache_file.name+'.tmp')
                        cache_tmp.write_text(json.dumps(cache,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                        cache_tmp.replace(cache_file);row['judge_status']='done'
                    except Exception as exc:
                        row['error']=True;row['judge_error_type']=type(exc).__name__
                        if is_quota_stop(exc):
                            row['judge_status']='stopped_quota'
                            row['judge_scores']='CHƯA CHẤM: dừng vì hạn mức'
                            stop_reason='dừng vì hạn mức (HTTP 429/quota); chạy lại với --resume sau khi quota hồi phục'
                        else: row['judge_status']='error'
                else:
                    row['judge_scores']='CHƯA CHẤM: --max-llm-calls';row['judge_status']='pending_budget'
            records.append(row);write_checkpoint(checkpoint,records)
            if stop_reason:
                break
        seed_conn.close()
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S');metrics='CHƯA ĐO' if a.judge=='off' else ('DỪNG VÌ HẠN MỨC' if stop_reason else 'see judge_scores; metric failures retained by type only')
    avg_input=sum(r.get('prompt_tokens_est',0) for r in records)/len(records) if records else 0
    avg_output=sum(r.get('completion_tokens_est',0) for r in records)/len(records) if records else 0
    meta={'command':'python evaluation/run_generation_eval.py '+(' --offline' if a.offline else f'--mode {a.mode} --judge {a.judge}'),
        'run_at_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version.split()[0],'ragas':'0.2.15','llama-index-core':'0.12.52',
        'golden_set_sha256':hashlib.sha256(Path(a.golden_set).read_bytes()).hexdigest(),'seed_catalog_hash':seed_hash,'sample_count':len(records),
        'retrieved_contexts_definition':'Product, stock, size, outfit, order or policy tool rows/results and RAG chunks that were actually provided/used for the answer. No phone, address, email, or full customer name is included.',
        'judge':a.judge,'judge_model':judge_model,'metrics':metrics,'random_seed':0,'rpm':a.rpm,'estimate':estimate,
        'average_tokens':{'input':avg_input,'output':avg_output},'stop_reason':stop_reason,
        'caveat':'Metric-evaluation caps count framework metric invocations. Frameworks may issue multiple internal model requests per metric.'}
    payload={'metadata':meta,'records':records,'judge_score_summary':summarize_scores(records),
             'behavior_metrics':'CHƯA ĐO: reviewed expectations and ownership-isolation test data are required'}
    jf=out/f'generation_{stamp}.json';jf.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cf=out/f'generation_{stamp}.csv';fields=['id','group','configuration','question','response','retrieved_contexts','degraded','latency_ms','prompt_tokens_est','completion_tokens_est','error','judge_scores','expected_behavior','reference_answer','mode']
    with cf.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
        for row in records:w.writerow({**row,'retrieved_contexts':json.dumps(row['retrieved_contexts'],ensure_ascii=False),'judge_scores':json.dumps(row['judge_scores'],ensure_ascii=False)})
    manual=out/'manual_review_20.csv'
    with manual.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','group','question','response','judge_scores','human_score_1_5','reviewer','notes']);w.writeheader()
        for row in records[:20]:w.writerow({k:row[k] for k in ('id','group','question','response','judge_scores')})
    print(json.dumps({'metadata':meta,'json':str(jf),'csv':str(cf),'manual_review':str(manual)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
