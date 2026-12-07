"""Collect chatbot answers and optionally evaluate them with Ragas/LlamaIndex."""
import argparse,csv,hashlib,json,math,os,sqlite3,sys,tempfile,time
from importlib.metadata import PackageNotFoundError, version
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
from evaluation.eval_utils import (
    estimate_judge_work, is_quota_stop, is_resumable_completed, judge_cache_key,
    load_checkpoint, select_samples, summarize_scores, write_checkpoint,
)
from evaluation.provider_budget import CallBudgetExceeded, ProviderBudget, STOP_REASON, provider_limits
METRICS=['faithfulness','response_relevancy','context_recall','llama_correctness']
REQUIRE_LLM_STOP='Dừng vì --require-llm: mẫu không nhận được câu trả lời do LLM tạo'
JUDGE_INIT_STOP='Dừng vì không khởi tạo được giám khảo'
GEMINI_QUOTA_STOP='Dừng vì Gemini hết hạn mức (HTTP 429); lưu checkpoint để tiếp tục khi quota khả dụng'

def digest(value): return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def evidence_contexts(trace):
    """Use the full verified evidence, not the shortened UI trace or user prompt."""
    augmented = trace.get("augmented_prompt")
    if isinstance(augmented, str) and augmented.strip():
        try:
            payload = json.loads(augmented)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and payload:
            return [json.dumps(payload, ensure_ascii=False, sort_keys=True)]
        if isinstance(payload, list):
            results = [call["result"] for call in payload
                       if isinstance(call, dict) and call.get("result") is not None]
            if results:
                return [json.dumps(result, ensure_ascii=False, sort_keys=True) for result in results]
        # Legacy lexical RAG prompt: only the retrieved documents are evidence.
        marker = "=== DỮ LIỆU SẢN PHẨM TRÍCH XUẤT (RETRIEVED CONTEXT) ==="
        if marker in augmented:
            body = augmented.split(marker, 1)[1].split("=== CÂU HỎI CỦA KHÁCH HÀNG ===", 1)[0].strip()
            return [body] if body.startswith("[Tài liệu ") else []
    results = [call["result"] for call in trace.get("tool_calls_executed", [])
               if isinstance(call, dict) and call.get("result") is not None]
    if results:
        return [json.dumps(result, ensure_ascii=False, sort_keys=True) for result in results]
    return [json.dumps(chunk, ensure_ascii=False, sort_keys=True) if not isinstance(chunk, str) else chunk
            for chunk in trace.get("retrieved_chunks", [])]


def evaluation_source_signature():
    paths = [ROOT / "seed_products.py"]
    for directory in ("services", "database", "config", "evaluation"):
        paths.extend(p for p in (ROOT / directory).rglob("*")
                     if p.is_file() and p.suffix in {".py", ".sql", ".yaml", ".txt"}
                     and "__pycache__" not in p.parts and "results" not in p.parts)
    paths.extend((ROOT / "config").glob("*.json"))
    return digest([(p.relative_to(ROOT).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
                   for p in sorted(set(paths))])


def evaluation_judge_signature(kind, model):
    packages = {}
    for name in ("ragas", "llama-index-core", "langchain-ollama", "langchain-google-genai",
                 "llama-index-llms-ollama", "llama-index-llms-google-genai"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    embedding = os.environ.get("EVAL_EMBEDDING_MODEL") or (
        "models/gemini-embedding-001" if kind == "gemini" else model if kind == "ollama" else None)
    return digest(["evidence-v2", kind, model, embedding, packages, METRICS, configured_judge_timeout()])


def configured_judge_model(kind):
    if kind=='gemini':
        return os.environ.get('EVAL_GEMINI_MODEL') or os.environ.get('GEMINI_MODEL','gemini-3.5-flash-lite')
    return os.environ.get('EVAL_OLLAMA_MODEL') if kind=='ollama' else 'off'


def make_judges(kind):
    if kind=='gemini':
        from langchain_google_genai import ChatGoogleGenerativeAI,GoogleGenerativeAIEmbeddings
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper
        model=configured_judge_model(kind)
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
        model=configured_judge_model(kind)
        if not model: raise SystemExit('Cần EVAL_OLLAMA_MODEL; không in hoặc yêu cầu API key.')
        base=os.environ.get('EVAL_OLLAMA_BASE_URL','http://localhost:11434')
        llm=LangchainLLMWrapper(ChatOllama(model=model,base_url=base,temperature=0))
        embeddings=LangchainEmbeddingsWrapper(OllamaEmbeddings(model=os.environ.get('EVAL_EMBEDDING_MODEL') or model,base_url=base))
        llama_llm=Ollama(model=model,base_url=base,request_timeout=float(configured_judge_timeout()),temperature=0)
        return llm,embeddings,llama_llm,model
    raise ValueError('Judge must be Gemini or Ollama')

def configured_judge_timeout():
    timeout = int(os.environ.get("EVAL_JUDGE_TIMEOUT_SECONDS", "120"))
    if not 1 <= timeout <= 1800:
        raise ValueError("EVAL_JUDGE_TIMEOUT_SECONDS must be between 1 and 1800")
    return timeout


def score_metric(row, name, evaluate_metric, budget):
    """Keep independent metric failures visible without discarding other scores."""
    scores = row["judge_scores"]
    errors = row.setdefault("metric_errors", {})
    value = scores.get(name)
    if type(value) in (int, float) and math.isfinite(value):
        errors.pop(name, None)
        return
    scores[name] = None
    errors.pop(name, None)
    budget.start_step()
    try:
        value = evaluate_metric()
        budget.check()
        if type(value) is not bool and value is not None and math.isfinite(float(value)):
            scores[name] = float(value)
        else:
            errors[name] = "NonFiniteOrMissingScore"
    except Exception as exc:
        # Do not swallow a hard request cap or provider quota error.
        budget.check()
        if isinstance(exc, CallBudgetExceeded) or is_quota_stop(exc):
            raise
        errors[name] = type(exc).__name__


def judge_one(row,llm,embeddings,llama_llm,budget,*,selected_metrics=None):
    selected=set(METRICS if selected_metrics is None else selected_metrics)
    if not selected or selected.difference(METRICS):
        raise ValueError('Invalid metric selection.')
    from ragas import EvaluationDataset,evaluate
    from ragas.metrics import Faithfulness,ResponseRelevancy,LLMContextRecall
    from ragas.run_config import RunConfig
    data=EvaluationDataset.from_list([{'user_input':row['question'],'response':row['response'],
        'retrieved_contexts':row['retrieved_contexts'],'reference':row['reference_answer']}])
    relevancy_class=ResponseRelevancy
    if 'response_relevancy' in selected and row.get('capture_relevancy_trace'):
        from evaluation.judge_diagnostics import trace_relevancy
        relevancy_class=trace_relevancy(ResponseRelevancy, row.setdefault('relevancy_trace', {}))
    ragas_metrics=[Faithfulness(llm=llm),relevancy_class(llm=llm,embeddings=embeddings),
        LLMContextRecall(llm=llm)]
    for name,metric in zip(METRICS,ragas_metrics):
        if name not in selected:
            continue
        def run_metric():
            scored=evaluate(dataset=data,metrics=[metric],llm=llm,embeddings=embeddings,
                            show_progress=False,raise_exceptions=True,
                            run_config=RunConfig(timeout=configured_judge_timeout(),max_retries=1,max_wait=10,max_workers=1))
            values=scored.to_pandas()[metric.name].tolist()
            return values[0] if values else None
        score_metric(row,name,run_metric,budget)
    from llama_index.core.evaluation import CorrectnessEvaluator

    def correctness():
        result=CorrectnessEvaluator(llm=llama_llm).evaluate(
            query=row['question'],response=row['response'],contexts=row['retrieved_contexts'],reference=row['reference_answer'])
        return result.score
    if 'llama_correctness' in selected:
        score_metric(row,'llama_correctness',correctness,budget)


def estimate_call_plan(samples, mode, judge, cap):
    tasks = ([] if mode=='rules' else ['generation'] if mode=='direct' else ['analysis','generation'])
    metrics = METRICS if judge!='off' else []
    steps=[(row['id'],task) for row in samples for task in [*tasks,*metrics]]
    setup_calls=int(judge=='gemini' and bool(samples))  # LlamaIndex reads models.get at construction.
    bounded=steps if cap is None else steps[:max(0,cap-setup_calls)]
    excluded={}
    for id_,task in steps[len(bounded):]:
        excluded.setdefault(id_,[]).append(task)
    by_id={row['id']:row for row in samples}

    def estimate(plan,setup):
        return {'provider_attempts_assumed':len(plan)+setup,
                'estimated_input_tokens':sum((len(by_id[id_]['question'])+len(by_id[id_].get('reference_answer',''))+603)//4
                                             for id_,_ in plan),
                'estimated_output_tokens':sum(256 if task=='generation' else 128 for _,task in plan)}

    return {**estimate_judge_work(samples,len(metrics),cap),
            'logical_generation_steps':len(tasks)*len(samples),
            'judge_initialization_requests':setup_calls,
            'logical_provider_step_floor':len(steps)+setup_calls, 'actual_call_cap':cap,
            'uncapped_demand_estimate':estimate(steps,setup_calls),
            'capped_demand_estimate':estimate(bounded,setup_calls if cap is None else min(setup_calls,cap)),
            'forecast_missing_by_sample':excluded,
            'estimate_limit':'Lập lịch giả định một request mỗi bước. Embedding, metric nhiều bước và retry có thể cần nhiều lượt hơn.'}


def generate_answer(engine,sample,mode):
    if mode=='rules':
        return engine._chat_with_local(sample['question'],sample.get('history',[]),None)
    if mode=='auto':
        return engine.chat_with_agent(sample['question'],sample.get('history',[]),None)
    client=engine.client
    if not client:
        raise ValueError('Thiếu Gemini client cho mode direct.')
    response=client.models.generate_content(model=engine.model,contents='Trả lời ngắn bằng tiếng Việt: '+sample['question'])
    answer=(getattr(response,'text','') or '').strip()
    if not answer:
        raise ValueError('Gemini không trả văn bản cho mode direct.')
    return {'answer':answer, 'rag_trace':{'generation_mode':'direct_no_rag'},'recommended_products':[]}


def answer_provenance(mode, trace, provider_attempted):
    gemini=trace.get('gemini',{})
    gemini_status=gemini.get('status')
    http_status=gemini.get('http_status')
    llm_answer=(mode=='auto' and trace.get('generation_mode')=='gemini_generated' and gemini_status=='called'
                or mode=='direct' and trace.get('generation_mode')=='direct_no_rag')
    return {
        'answer_source':'llm' if llm_answer else 'rules' if mode=='rules' else 'rules_fallback',
        'llm_attempted':mode!='rules' and (llm_answer or provider_attempted or http_status is not None
                                          or gemini_status=='called'),
        'answer_verification':trace.get('answer_verification'),
        'llm_failed':mode=='auto' and gemini_status=='error',
        'gemini_status':gemini_status,
        'gemini_http_status':http_status,
    }


def is_verified_template(row):
    return (row.get("answer_source") == "rules_fallback"
            and (row.get("answer_verification") or {}).get("status") == "replaced")


def is_completed_clarification(row):
    """An intentional backend question is not a provider failure to retry."""
    return (row.get("generation_done") is True
            and row.get("answer_source") == "rules_fallback"
            and row.get("gemini_status") == "skipped_clarification"
            and row.get("llm_attempted") is False
            and row.get("llm_failed") is False
            and row.get("judge_status") == "skipped_rules_fallback"
            and not row.get("error") and not row.get("judge_scores")
            and bool(str(row.get("response") or "").strip()))


def summarize_answer_sources(records):
    generated=[row for row in records if row.get('generation_done')]
    llm=sum(row.get('answer_source')=='llm' for row in generated)
    fallback=sum(row.get('answer_source')=='rules_fallback' for row in generated)
    count=len(generated)
    return {'generated_samples':count,'llm_answers':llm,'rules_fallback_answers':fallback,
            'rules_answers':count-llm-fallback,
            'verified_template_answers':sum(is_verified_template(row) for row in generated),
            'llm_fraction':llm/count if count else None,
            'rules_fallback_fraction':fallback/count if count else None}


def evaluation_coverage(samples, records, mode, judge, judge_verified_templates=False):
    """Explicit denominators; skipped/failed/unstarted are never zero scores."""
    present = {row["id"]: row for row in records}

    def summarize(selected):
        rows = [present[sample["id"]] for sample in selected if sample["id"] in present]
        generated = [row for row in rows if row.get("generation_done")]
        primary_source = "rules" if mode == "rules" else "llm"
        primary = [row for row in generated if row.get("answer_source") == primary_source]
        templates = [row for row in generated if is_verified_template(row)]
        eligible = [] if judge == "off" else primary + (templates if judge_verified_templates else [])

        def finite_score(row, metric):
            value = (row.get("judge_scores") or {}).get(metric)
            return type(value) in (int, float) and math.isfinite(value)

        return {
            "selected_N": len(selected), "generated_N": len(generated),
            "not_generated_N": len(selected) - len(generated),
            "primary_source_N": len(primary), "verified_template_N": len(templates),
            "judge_eligible_N": len(eligible),
            "generated_not_eligible_N": len(generated) - len(eligible),
            "all_metrics_complete_N": sum(all(finite_score(row, metric) for metric in METRICS)
                                          for row in eligible),
            "metrics": {
                metric: {
                    "scored_N": sum(finite_score(row, metric) for row in eligible),
                    "eligible_N": len(eligible),
                    "selected_N": len(selected),
                    "eligible_fraction_scored": (
                        sum(finite_score(row, metric) for row in eligible) / len(eligible)
                        if eligible else None),
                    "selected_fraction_scored": (
                        sum(finite_score(row, metric) for row in eligible) / len(selected)
                        if selected else None),
                } for metric in METRICS
            },
        }

    groups = {}
    for sample in samples:
        groups.setdefault(sample["group"], []).append(sample)
    return {"all": summarize(samples),
            "by_group": {group: summarize(selected) for group, selected in groups.items()}}


def missing_by_sample(samples,records,judge):
    present={row['id']:row for row in records}
    missing={}
    for sample in samples:
        row=present.get(sample['id'],{})
        tasks=[] if row.get('generation_done') else ['generation']
        if judge!='off':
            scores=row.get('judge_scores',{})
            tasks.extend(name for name in METRICS if scores.get(name) is None)
        if tasks:
            missing[sample['id']]=tasks
    return missing


def collect_samples(samples, *, mode, judge, judge_model, golden_hash, engine, judges, budget,
                    record_path, cache_path, resume=False, require_llm=False, judge_factory=None,
                    sample_times=None, generation_signature=None, judge_signature=None,
                    judge_verified_templates=False, stop_on_gemini_quota=False):
    saved=load_checkpoint(record_path) if resume else []
    eligible_ids={sample['id'] for sample in samples}
    prior={row['id']:row for row in saved if row.get('id') in eligible_ids and row.get('mode')==mode
           and row.get('judge_model')==judge_model and row.get('golden_set_sha256')==golden_hash
           and row.get('generation_signature')==generation_signature
           and row.get('judge_signature')==judge_signature
           and (mode=='rules' or row.get('answer_source')=='llm'
                or (judge_verified_templates and is_verified_template(row))
                or (mode=='auto' and not require_llm and is_completed_clarification(row)))}
    for row in prior.values():
        if mode=='rules':
            row.update(answer_provenance(mode, {}, False))
    reported={key:row for key,row in prior.items() if is_resumable_completed(row)}
    cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    stop_reason=None
    for sample in samples:
        id_=sample['id']
        if id_ in reported:
            continue
        start=time.perf_counter()
        row={'id':id_,'group':sample['group'],'question':sample['question'],'reference_answer':sample['reference_answer'],
             'expected_behavior':sample['expected_behavior'],'mode':mode,'judge_model':judge_model,
             'golden_set_sha256':golden_hash,'generation_done':False,'response':'','retrieved_contexts':[],
             'generation_signature':generation_signature,'judge_signature':judge_signature,
             'prompt_tokens_est':0,'completion_tokens_est':0,'degraded':False,'error':False,'judge_scores':{},
             'answer_source':None,'llm_attempted':False,'llm_failed':False,'gemini_status':None,
             'gemini_http_status':None,
             'configuration':{'rules':'A_rules_only','auto':'B_auto_agentic','direct':'C_direct_no_rag'}[mode],
             **prior.get(id_,{})}
        row.update(error=False,judge_status='pending')
        row.pop('judge_error_type',None)
        starting_calls=budget.calls
        generating=not row['generation_done']
        initializing_judge=False
        try:
            if generating:
                budget.start_step()
                answer=generate_answer(engine,sample,mode)
                trace=answer.get('rag_trace',{})
                contexts=evidence_contexts(trace)
                response=answer.get('answer','')
                provenance=answer_provenance(mode, trace, budget.calls>starting_calls)
                row.update(generation_done=True,response=response,retrieved_contexts=contexts,
                           degraded=provenance['answer_source']!='llm' or bool(answer.get('degraded')),
                           prompt_tokens_est=(len(sample['question'])+sum(map(len,contexts)))//4,
                           completion_tokens_est=len(response)//4,**provenance)
                generating=False
                budget.check()
            # Production deliberately catches Gemini errors and returns a local
            # answer. An evaluation must optionally stop rather than treat a
            # quota-induced fallback as a completed sample.
            if (stop_on_gemini_quota and mode=='auto'
                    and row.get('answer_source')=='rules_fallback'
                    and str(row.get('gemini_http_status'))=='429'):
                stop_reason=GEMINI_QUOTA_STOP
                row.update(generation_done=False, response='', retrieved_contexts=[],
                           judge_scores={}, judge_status='stopped_quota')
            elif require_llm and row['answer_source']!='llm':
                stop_reason=f"{REQUIRE_LLM_STOP} ({id_})."
                row['judge_status']='stopped_require_llm'
            elif row['answer_source']=='rules_fallback' and not (
                    judge_verified_templates and is_verified_template(row)):
                row['judge_status']='skipped_rules_fallback'
            elif judge=='off':
                row['judge_status']='judge_off'
            else:
                key=judge_cache_key(row['question'],row['response'],row['retrieved_contexts'],
                                    digest([judge, judge_model, judge_signature, row['reference_answer'], 'evidence-v2']))
                if key in cache:
                    row.update(judge_scores=cache[key],judge_status='cached')
                else:
                    if judges is None:
                        initializing_judge=True
                        budget.start_step()
                        judges=judge_factory()
                        budget.check()
                        initializing_judge=False
                    judge_one(row,*judges,budget)
                    budget.check()
                    if all(row['judge_scores'].get(metric) is not None for metric in METRICS):
                        cache[key]=row['judge_scores']
                        temporary=cache_path.with_suffix('.tmp')
                        temporary.write_text(json.dumps(cache,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                        temporary.replace(cache_path)
                        row['judge_status']='done'
                    else:
                        row['judge_status']='incomplete_metrics'
        except Exception as exc:
            if generating and mode!='rules':
                row.update(llm_attempted=budget.calls>starting_calls,llm_failed=not budget.denied)
            if isinstance(exc,CallBudgetExceeded) or budget.denied:
                stop_reason=STOP_REASON
                row['judge_status']='stopped_call_budget'
            elif is_quota_stop(exc):
                stop_reason='dừng vì hạn mức nhà cung cấp (HTTP 429/quota)'
                row['judge_status']='stopped_quota'
            else:
                if require_llm and generating:
                    stop_reason=f"{REQUIRE_LLM_STOP} ({id_}, {type(exc).__name__})."
                    row['judge_status']='stopped_require_llm'
                else:
                    row['judge_status']='error'
                    if initializing_judge:
                        stop_reason=f"{JUDGE_INIT_STOP} ({type(exc).__name__})."
                row['error']=True
                row['judge_error_type']=type(exc).__name__
        elapsed=(time.perf_counter()-start)*1000
        row['latency_ms']=round(row.get('latency_ms',0)+elapsed,2)
        if sample_times is not None:
            sample_times.append(elapsed)
        reported[id_]=row
        checkpoint={**prior,**reported}
        write_checkpoint(record_path,[checkpoint[s['id']] for s in samples if s['id'] in checkpoint])
        if stop_reason:
            print(stop_reason+' Có thể tiếp tục bằng --resume.',file=sys.stderr)
            break
    return [reported[s['id']] for s in samples if s['id'] in reported],stop_reason

def main():
    require_explicit_temp_db()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--golden-set',type=Path,default=ROOT/'evaluation/data/golden_set.jsonl')
    parser.add_argument('--results-dir',type=Path,default=ROOT/'evaluation/results')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--sample',type=int)
    parser.add_argument('--max-llm-calls',type=int)
    parser.add_argument('--allow-partial',action='store_true')
    parser.add_argument('--require-llm',action='store_true',
                        help='Dừng trước khi chấm nếu một mẫu không nhận được câu trả lời LLM.')
    parser.add_argument('--rpm',type=int,default=10)
    parser.add_argument('--mode',choices=['rules','auto','llm','direct'],default='rules')
    parser.add_argument('--judge',choices=['gemini','ollama','off'],default='off')
    parser.add_argument('--judge-verified-templates',action='store_true',
                        help='Chấm riêng template do verifier render; không gộp vào điểm LLM.')
    parser.add_argument('--stop-on-gemini-quota',action='store_true',
                        help='Dừng và lưu checkpoint nếu Gemini trả HTTP 429, kể cả khi chatbot đã fallback.')
    parser.add_argument('--resume',action='store_true')
    a=parser.parse_args()
    if a.sample is not None and a.sample<1:
        parser.error('--sample phải >= 1.')
    if a.max_llm_calls is not None and a.max_llm_calls<0:
        parser.error('--max-llm-calls phải >= 0.')
    if a.rpm<1:
        parser.error('--rpm phải >= 1.')
    if a.require_llm and (a.offline or a.mode=='rules'):
        parser.error('--require-llm cần --mode auto, llm hoặc direct và không dùng --offline.')
    if a.mode=='llm':
        a.mode='auto'
    if a.stop_on_gemini_quota and (a.mode!='auto' or a.offline):
        parser.error('--stop-on-gemini-quota cần --mode auto hoặc llm, không dùng --offline.')
    if a.judge_verified_templates and (a.mode!='auto' or a.offline or a.judge=='off' or a.require_llm):
        parser.error('--judge-verified-templates cần --mode auto và judge thật, không dùng cùng --require-llm.')
    if a.offline:
        if a.judge!='off':
            parser.error('--offline dùng --judge off.')
        a.mode='rules'
    content=a.golden_set.read_bytes()
    golden_hash=hashlib.sha256(content).hexdigest()
    samples=select_samples([json.loads(x) for x in content.decode('utf-8-sig').splitlines() if x.strip()],a.sample)
    if not samples:
        parser.error('Golden set không có mẫu.')
    estimate=estimate_call_plan(samples,a.mode,a.judge,a.max_llm_calls)
    under_planned=bool(estimate['forecast_missing_by_sample'])
    if a.dry_run:
        print(json.dumps({'mode':'dry-run','samples':len(samples),'judge':a.judge,
                          'would_refuse_without_allow_partial':under_planned,**estimate},ensure_ascii=False,indent=2))
        return
    if under_planned and not a.allow_partial:
        parser.error(f"Cần ít nhất {estimate['logical_provider_step_floor']} bước lập lịch. Dùng --allow-partial nếu chấp nhận thiếu chỉ số.")
    if under_planned:
        print('Dự báo mẫu/metric thiếu với trần đã chọn: '+json.dumps(estimate['forecast_missing_by_sample'],ensure_ascii=False),file=sys.stderr)
    if not a.offline and a.judge=='off':
        parser.error('Chọn --judge gemini hoặc --judge ollama, hoặc dùng --offline.')
    key=os.environ.get('GEMINI_API_KEY','').strip()
    if (a.judge=='gemini' or a.mode=='direct' or a.stop_on_gemini_quota) and (
            not key or key=='your_gemini_api_key_here'):
        parser.error('Cần GEMINI_API_KEY từ môi trường.')
    try:
        judge_timeout=configured_judge_timeout()
    except ValueError as error:
        parser.error(str(error))
    judge_model=configured_judge_model(a.judge)
    if a.judge=='ollama' and not judge_model:
        parser.error('Cần EVAL_OLLAMA_MODEL.')
    if a.offline:
        os.environ.pop('GEMINI_API_KEY',None)
    os.environ.update({'DISABLE_ORDER_EXPIRY_SCHEDULER':'1','SECRET_KEY':'offline-evaluation-only',
                       'GOOGLE_GENAI_USE_VERTEXAI':'false','RAGAS_DO_NOT_TRACK':'true'})
    out=a.results_dir
    out.mkdir(parents=True,exist_ok=True)
    budget=ProviderBudget(a.max_llm_calls,a.rpm)
    sample_times=[]
    native_gemini=a.mode in {'auto','direct'} and bool(os.environ.get('GEMINI_API_KEY'))
    with tempfile.TemporaryDirectory(prefix='aura-generation-eval-') as tmp, provider_limits(budget,native_gemini=native_gemini,judge=a.judge):
        db=Path(tmp)/'seed.sqlite'
        os.environ['AURA_DB_PATH']=str(db)
        from seed_products import seed_catalog
        seed_catalog(db,write_index_html=False,image_dir=Path(tmp)/'images')
        from database import db as dbmod
        dbmod.DB_PATH=str(db)
        from services.agentic_rag import AgenticRAGEngine
        engine=AgenticRAGEngine()
        with closing(sqlite3.connect(db)) as seed_conn:
            seed_rows=[tuple(x) for x in seed_conn.execute('SELECT p.id,p.name,p.price,p.discount_price,p.material,p.style,p.size_guide,p.description,p.category_id,p.is_published,v.sku,v.color,v.size,v.stock_quantity FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id')]
        seed_hash=digest(seed_rows)
        generation_signature=digest([evaluation_source_signature(), seed_hash,
                                     a.mode, engine.model, engine.thinking_level, engine.analysis_tool_mode])
        judge_signature=evaluation_judge_signature(a.judge, judge_model)
        if a.judge_verified_templates:
            judge_signature=digest([judge_signature, 'judge-verified-templates-v1'])
        checkpoint=out/'generation_checkpoint.jsonl'
        records,stop_reason=collect_samples(
            samples,mode=a.mode,judge=a.judge,judge_model=judge_model,golden_hash=golden_hash,
            engine=engine,judges=None,budget=budget,judge_factory=lambda: make_judges(a.judge)[:3],
            record_path=checkpoint,cache_path=out/'judge_cache.json',resume=a.resume,
            require_llm=a.require_llm,sample_times=sample_times,
            generation_signature=generation_signature,judge_signature=judge_signature,
            judge_verified_templates=a.judge_verified_templates,
            stop_on_gemini_quota=a.stop_on_gemini_quota,
        )
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f');metrics='CHƯA ĐO' if a.judge=='off' else ('DỪNG VÌ HẠN MỨC' if stop_reason else 'see judge_scores; metric failures retained by type only')
    avg_input=sum(r.get('prompt_tokens_est',0) for r in records)/len(records) if records else 0
    avg_output=sum(r.get('completion_tokens_est',0) for r in records)/len(records) if records else 0
    sources=summarize_answer_sources(records)
    meta={'command':'python evaluation/run_generation_eval.py '+(' --offline' if a.offline else f'--mode {a.mode} --judge {a.judge}'),
        'run_at_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version.split()[0],'ragas':'0.2.15','llama-index-core':'0.12.52',
        'golden_set_sha256':golden_hash,'seed_catalog_hash':seed_hash,'sample_count':len(records),
        'retrieved_contexts_definition':'Product, stock, size, outfit, order or policy tool rows/results and RAG chunks that were actually provided/used for the answer. No phone, address, email, or full customer name is included.',
        'judge':a.judge,'judge_model':judge_model,'generator_model':engine.model,'metrics':metrics,'random_seed':0,'rpm':a.rpm,'estimate':estimate,
        'average_tokens':{'input':avg_input,'output':avg_output},'stop_reason':stop_reason,
        'answer_sources':sources,
        'intentional_clarification_count':sum(is_completed_clarification(row) for row in records),
        'selected_sample_count':len(samples),'require_llm':a.require_llm,
        'judge_verified_templates':a.judge_verified_templates,
        'stop_on_gemini_quota':a.stop_on_gemini_quota,
        'judge_timeout_seconds':judge_timeout,
        'embedding_model':os.environ.get('EVAL_EMBEDDING_MODEL') or (
            'models/gemini-embedding-001' if a.judge=='gemini' else judge_model if a.judge=='ollama' else None),
        'generation_signature':generation_signature,'judge_signature':judge_signature,
        'processed_sample_count':len(sample_times),
        'average_sample_time_ms':round(sum(sample_times)/len(sample_times),2) if sample_times else None,
        'provider_usage':budget.snapshot(),'missing_by_sample':missing_by_sample(samples,records,a.judge),
        'caveat':'SDK attempts include failed requests. Token totals include only usage supplied by the provider; null means unavailable.'}
    score_source='rules' if a.mode=='rules' else 'llm'
    score_rows=[row for row in records if row.get('answer_source')==score_source]
    template_rows=[row for row in records if is_verified_template(row)]
    payload={'metadata':meta,'records':records,'judge_score_source':score_source,
             'judge_score_summary':summarize_scores(score_rows),
             'verified_template_score_summary':summarize_scores(template_rows),
             'verified_template_scoring_enabled':a.judge_verified_templates,
             'evaluation_coverage':evaluation_coverage(samples, records, a.mode, a.judge, a.judge_verified_templates),
             'behavior_metrics':'CHƯA ĐO: reviewed expectations and ownership-isolation test data are required'}
    jf=out/f'generation_{stamp}.json';jf.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cf=out/f'generation_{stamp}.csv';fields=['id','group','configuration','question','response','retrieved_contexts',
        'answer_source','llm_attempted','llm_failed','gemini_status','gemini_http_status','judge_status',
        'degraded','answer_verification','latency_ms','prompt_tokens_est','completion_tokens_est','error','judge_scores',
        'expected_behavior','reference_answer','mode','metric_errors']
    with cf.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
        for row in records:w.writerow({**row,'retrieved_contexts':json.dumps(row['retrieved_contexts'],ensure_ascii=False),'judge_scores':json.dumps(row['judge_scores'],ensure_ascii=False),'answer_verification':json.dumps(row.get('answer_verification'),ensure_ascii=False)})
    manual=out/f'manual_review_{stamp}.csv'
    with manual.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','group','question','response','answer_source','judge_scores','human_score_1_5','reviewer','notes']);w.writeheader()
        for row in records[:20]:w.writerow({k:row[k] for k in ('id','group','question','response','answer_source','judge_scores')})
    print(json.dumps({'metadata':meta,'json':str(jf),'csv':str(cf),'manual_review':str(manual)},ensure_ascii=False,indent=2))
    if sources['rules_fallback_answers']:
        count,total=sources['rules_fallback_answers'],sources['generated_samples']
        warning_detail = (
            'Template kiểm chứng được chấm riêng; fallback khác không chấm. Không tính vào điểm LLM.'
            if a.judge_verified_templates
            else 'Các câu này không gửi giám khảo và không tính vào điểm LLM.'
        )
        print(f'CẢNH BÁO: {count}/{total} ({count/total:.1%}) câu trả lời từ rules_fallback. '
              + warning_detail, file=sys.stderr)
    return int(bool(stop_reason and stop_reason.startswith((REQUIRE_LLM_STOP,JUDGE_INIT_STOP))))


if __name__=='__main__':
    raise SystemExit(main())
