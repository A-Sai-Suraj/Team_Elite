import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '@/services/api';
import { User } from '@/types';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    name: string;
    email: string;
    password: string;
    campus_id: string;
    roll_number?: string;
    program?: string;
  }) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('campusassist_user');
    try {
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem('campusassist_token')
  );
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    const currentToken = localStorage.getItem('campusassist_token');
    if (!currentToken) {
      setUser(null);
      setToken(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>('/auth/me');
      setUser(data);
      setToken(currentToken);
      localStorage.setItem('campusassist_user', JSON.stringify(data));
    } catch {
      localStorage.removeItem('campusassist_token');
      localStorage.removeItem('campusassist_user');
      setUser(null);
      setToken(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const { data } = await api.post('/auth/login', { email, password });
    localStorage.setItem('campusassist_token', data.access_token);
    localStorage.setItem('campusassist_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload: {
    name: string;
    email: string;
    password: string;
    campus_id: string;
    roll_number?: string;
    program?: string;
  }): Promise<User> => {
    const { data } = await api.post('/auth/register', payload);
    localStorage.setItem('campusassist_token', data.access_token);
    localStorage.setItem('campusassist_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    const existingToken = localStorage.getItem('campusassist_token');
    if (existingToken) {
      api
        .post('/auth/logout', {}, { headers: { Authorization: `Bearer ${existingToken}` } })
        .catch(() => {});
    }
    localStorage.removeItem('campusassist_token');
    localStorage.removeItem('campusassist_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
