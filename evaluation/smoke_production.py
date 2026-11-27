"""Production-config smoke checks against an isolated temporary SQLite DB."""
import os,re,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluation.safety import require_explicit_temp_db
def main():
    require_explicit_temp_db()
    with tempfile.TemporaryDirectory(prefix='aura-prod-smoke-') as tmp:
        os.environ.update({'AURA_DB_PATH':str(Path(tmp)/'prod.sqlite'),'APP_ENV':'production','SECRET_KEY':'smoke-only-secret-not-for-use',
            'FLASK_DEBUG':'0','FLASK_COOKIE_SECURE':'1','ALLOW_PAYMENT_SIMULATION':'0','DISABLE_ORDER_EXPIRY_SCHEDULER':'1','CHATBOT_MODE':'auto','CHATBOT_ENABLED':'1',
            'GEMINI_API_KEY':'','GEMINI_MODEL':'gemini-3.5-flash-lite'})
        from database import db
        db.DB_PATH=os.environ['AURA_DB_PATH']
        import app as mod
        c=mod.app.test_client()
        rows=[]
        def check(name,ok): rows.append((name,bool(ok)))
        home=c.get('/');check('app_start_and_home_200',home.status_code==200)
        health=c.get('/api/health');check('health_ok',health.status_code==200 and health.get_json().get('status')=='ok')
        chat=c.post('/api/ai/chat',json={'message':'Bạn là ai?'});body=chat.get_data(as_text=True)
        check('chatbot_degraded_valid',chat.status_code==200 and chat.get_json().get('data',{}).get('degraded') is True)
        check('no_secret_pattern_in_chat',not re.search(r'AIza[0-9A-Za-z_-]{20,}|(?i:secret|api[_ -]?key)\s*[:=]\s*[^\s"]{8,}',body))
        callback=c.post('/api/payment/simulate-callback',json={});check('simulate_callback_blocked',callback.status_code==403)
        headers=home.headers
        check('security_headers',all(x in headers for x in ('Content-Security-Policy','X-Content-Type-Options','X-Frame-Options')))
        check('api_security_headers','Content-Security-Policy' in health.headers)
        for name,ok in rows: print(f"{'PASS' if ok else 'FAIL'} {name}")
        if not all(ok for _,ok in rows): raise SystemExit(1)
if __name__=='__main__':main()
