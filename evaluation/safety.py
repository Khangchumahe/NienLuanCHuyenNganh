"""Fail-closed guards shared by evaluation command line tools."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_DB = (ROOT / "database" / "store.db").resolve()


def require_explicit_temp_db():
    supplied = os.environ.get("AURA_DB_PATH")
    if not supplied:
        raise SystemExit(
            "Từ chối chạy evaluation: hãy đặt AURA_DB_PATH tường minh tới DB tạm "
            "(ví dụ %TEMP%/aura-eval.db)."
        )
    if Path(supplied).resolve() == REAL_DB:
        raise SystemExit(
            "Từ chối chạy evaluation: AURA_DB_PATH đang trỏ tới database/store.db thật; hãy dùng DB tạm."
        )
