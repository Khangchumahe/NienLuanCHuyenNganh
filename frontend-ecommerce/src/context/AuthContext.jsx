import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { loginSession, logoutSession, readSession, registerAccount } from '../lib/authApi';

const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [status, setStatus] = useState('loading');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const lock = useRef(false);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    readSession({ signal: controller.signal }).then(value => {
      if (!active) return;
      setSession(value); setStatus(value ? 'authenticated' : 'anonymous'); setError('');
    }).catch(err => {
      if (!active) return;
      setSession(null); setStatus('error'); setError(err.message);
    }).finally(() => clearTimeout(timer));
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [revision]);
  function refresh() {
    if (lock.current || status === 'loading') return;
    setSession(null); setStatus('loading'); setError(''); setRevision(n => n + 1);
  }
  async function run(action) {
    if (lock.current || status === 'loading') throw new Error('Đang xử lý xác thực.');
    lock.current = true; setBusy(true); setError('');
    try { return await action(); }
    catch (err) { setError(err.message); throw err; }
    finally { lock.current = false; setBusy(false); }
  }
  const login = credentials => run(async () => {
    if (status !== 'anonymous') throw new Error('Hãy kiểm tra phiên trước khi đăng nhập.');
    const value = await loginSession(credentials);
    setSession(value); setStatus('authenticated');
  });
  const register = credentials => run(async () => {
    if (status !== 'anonymous') throw new Error('Hãy kiểm tra phiên trước khi đăng ký.');
    await registerAccount(credentials);
  });
  const logout = () => run(async () => {
    if (!session) throw new Error('Không có phiên để đăng xuất.');
    await logoutSession(session.csrfToken);
    setSession(null); setStatus('anonymous');
  });
  return <AuthContext.Provider value={{ user: session?.user ?? null, csrfToken: session?.csrfToken ?? null, status, busy, error, refresh, login, register, logout }}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('AuthProvider is required');
  return value;
}
