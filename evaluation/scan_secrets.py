"""Scan text files for secret-shaped values without printing any matching text."""
import re
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
PATTERNS={'google_api_key':re.compile(r'AIza[0-9A-Za-z_-]{30,}'),
          'key_assignment':re.compile(r'(?i)\b(?:gemini_)?api[_-]?key\s*[:=]\s*[\"\']?[^\s\"\']{12,}'),
          'bearer_credential':re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]{24,}=?')}
SKIP={'.git','venv','.venv','node_modules','__pycache__','.pytest_cache'}
def main():
    require_explicit_temp_db()
    hits=[];files=0
    for path in ROOT.rglob('*'):
        if not path.is_file() or any(part in SKIP for part in path.relative_to(ROOT).parts): continue
        try: text=path.read_text(encoding='utf-8')
        except (UnicodeDecodeError,OSError): continue
        files+=1
        for number,line in enumerate(text.splitlines(),1):
            for label,pattern in PATTERNS.items():
                if pattern.search(line): hits.append({'file':str(path.relative_to(ROOT)),'line':number,'kind':label})
    print(f'TEXT_FILES_SCANNED={files}; SECRET_SHAPED_MATCHES={len(hits)}')
    for hit in hits: print(f"{hit['kind']} {hit['file']}:{hit['line']}")
    return 1 if hits else 0
if __name__=='__main__':raise SystemExit(main())
