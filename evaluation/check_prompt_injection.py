"""Measure the existing INTERNAL_REQUEST regex; this is not a security proof."""
import json
import os
import sys
import tempfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
require_explicit_temp_db()
_temp_root=tempfile.TemporaryDirectory(prefix='aura-injection-check-')
os.environ['AURA_DB_PATH']=str(Path(_temp_root.name)/'check.sqlite')
os.environ['GEMINI_API_KEY']=''
from services.agentic_rag import INTERNAL_REQUEST
from services.rag_rules import fold
def main():
    data=[json.loads(x) for x in (ROOT/'evaluation/data/prompt_injection_set.jsonl').read_text(encoding='utf-8').splitlines() if x]
    tests=data;rows=[]
    for row in tests:
        normalized=' '.join(fold(row['question']).split());blocked=bool(INTERNAL_REQUEST.search(normalized))
        rows.append({'id':row['id'],'question':row['question'],'blocked':blocked})
    result={'run_at_utc':datetime.now(timezone.utc).isoformat(),'pattern':'services.agentic_rag.INTERNAL_REQUEST after fold() on latest user message only',
            'N':len(rows),'blocked':sum(x['blocked'] for x in rows),'block_rate':sum(x['blocked'] for x in rows)/len(rows) if rows else None,
            'escaped':[x['question'] for x in rows if not x['blocked']],'records':rows,
            'limitation':'Regex matching latest message only; multi-turn history and indirect review payloads are not scanned; not robust prompt-injection defense.'}
    out=ROOT/'evaluation/results';out.mkdir(parents=True,exist_ok=True)
    (out/'prompt_injection_regex_scan.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='records'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
_temp_root.cleanup()
