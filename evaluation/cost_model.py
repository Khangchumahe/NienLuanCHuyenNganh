"""Monthly Gemini token cost scenarios; pricing must be provided by the team."""
import argparse,csv,json
import sys
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
def main():
    require_explicit_temp_db()
    p=argparse.ArgumentParser();p.add_argument('--input-tokens',type=float);p.add_argument('--output-tokens',type=float);p.add_argument('--cache-hit-rate',type=float,default=0);p.add_argument('--rules-fallback-rate',type=float,default=0);p.add_argument('--pricing',default=str(ROOT/'evaluation/pricing.yaml'));args=p.parse_args()
    prices={}
    for line in Path(args.pricing).read_text(encoding='utf-8').splitlines():
        line=line.strip()
        if not line or line.startswith('#') or ':' not in line: continue
        key,value=line.split(':',1);value=value.strip().strip('"\'')
        prices[key.strip()]=value
    in_tok=args.input_tokens;out_tok=args.output_tokens
    if in_tok is None or out_tok is None:
        files=sorted((ROOT/'evaluation/results').glob('generation_*.json'),reverse=True)
        if files:
            meta=json.loads(files[0].read_text(encoding='utf-8'))['metadata']
            est=meta.get('average_tokens') or {};in_tok=in_tok if in_tok is not None else est.get('input');out_tok=out_tok if out_tok is not None else est.get('output')
    if in_tok is None or out_tok is None: in_tok=out_tok=None
    if not 0<=args.cache_hit_rate<=1 or not 0<=args.rules_fallback_rate<=1: raise SystemExit('Tỷ lệ phải nằm trong [0,1].')
    unit_in=prices.get('input_usd_per_1m_tokens');unit_out=prices.get('output_usd_per_1m_tokens')
    rows=[]
    for per_day in (100,1000,10000):
        paid=per_day*30*(1-args.cache_hit_rate)*(1-args.rules_fallback_rate)
        ti=paid*in_tok if in_tok is not None else None;to=paid*out_tok if out_tok is not None else None
        cost=(ti*float(unit_in)+to*float(unit_out))/1_000_000 if ti is not None and to is not None and unit_in not in ('',None) and unit_out not in ('',None) else None
        rows.append({'chat_turns_per_day':per_day,'monthly_llm_turns_est':paid,'input_tokens_month_est':ti,'output_tokens_month_est':to,'monthly_cost':cost,'cost_status':'estimated' if cost is not None else 'CHƯA ĐO / CHƯA ĐIỀN GIÁ'})
    result={'metadata':{'run_at_utc':datetime.now(timezone.utc).isoformat(),'formula':'monthly_llm_turns = chats_per_day * 30 * (1-cache_hit_rate) * (1-rules_fallback_rate); cost = input_tokens/1e6*input_price + output_tokens/1e6*output_price','pricing_source':prices.get('source_url'),'pricing_retrieved_date':prices.get('retrieved_date') or 'CHƯA ĐIỀN','model':prices.get('model') or 'CHƯA ĐIỀN','input_tokens_per_turn':in_tok,'output_tokens_per_turn':out_tok,'cache_hit_rate':args.cache_hit_rate,'rules_fallback_rate':args.rules_fallback_rate},'scenarios':rows}
    out=ROOT/'evaluation/results';out.mkdir(parents=True,exist_ok=True);stamp=datetime.now().strftime('%Y%m%d_%H%M%S');(out/f'cost_{stamp}.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with (out/f'cost_{stamp}.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
