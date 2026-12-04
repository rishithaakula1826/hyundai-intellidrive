import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { api } from '../services/api';
import type { User } from '../types';

interface AuthValue { user: User | null; loading: boolean; login: (email: string, password: string) => Promise<void>; register: (email: string, password: string) => Promise<void>; logout: () => Promise<void>; refresh: () => Promise<void> }
const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const refresh = async () => { try { const res = await api.get<User>('/api/auth/me'); setUser(res.data); } catch { setUser(null); } finally { setLoading(false); } };
  useEffect(() => { void refresh(); }, []);
  const value = useMemo<AuthValue>(() => ({
    user, loading,
    login: async (email, password) => { const res = await api.post<User>('/api/auth/login', { email, password }); setUser(res.data); },
    register: async (email, password) => { const res = await api.post<User>('/api/auth/register', { email, password }); setUser(res.data); },
    logout: async () => { try { await api.post('/api/auth/logout'); } finally { setUser(null); } },
    refresh,
  }), [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth() { const value = useContext(AuthContext); if (!value) throw new Error('useAuth must be used inside AuthProvider'); return value; }
