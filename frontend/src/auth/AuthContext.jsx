
import { createContext, useContext, useEffect, useState } from 'react';
import { apiFetch } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [role, setRole] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let migrated = localStorage.getItem('school_token');

    if (!migrated) {
      const legacyToken = localStorage.getItem('gfa_portal_token');

      if (legacyToken) {
        migrated = legacyToken;
        localStorage.setItem('school_token', legacyToken);
      }
    }

    localStorage.removeItem('gfa_portal_token');
    localStorage.removeItem('gfa_portal_student');

    if (!migrated) {
      setLoading(false);
      return;
    }

    apiFetch('/auth/me/', { auth: true })
      .then((data) => {
        setToken(migrated);
        setUser(data.user);
        setRole(data.user.role);
      })
      .catch(() => {
        localStorage.removeItem('school_token');
        setToken(null);
        setUser(null);
        setRole(null);
      })
      .finally(() => setLoading(false));
  }, []);

  async function login(identifier, password) {
    const data = await apiFetch('/auth/login/', {
      method: 'POST',
      body: { identifier, password },
      auth: false,
    });

    localStorage.setItem('school_token', data.token);
    setToken(data.token);
    setUser(data.user);
    setRole(data.user.role);

    return data.user;
  }

  async function refreshUser() {
    const data = await apiFetch('/auth/me/', { auth: true });

    setUser(data.user);
    setRole(data.user.role);

    return data.user;
  }

  async function logout() {
    try {
      await apiFetch('/auth/logout/', { method: 'POST' });
    } catch {
      // Clear the local session even if the server is unavailable.
    }

    localStorage.removeItem('school_token');
    setToken(null);
    setUser(null);
    setRole(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, role, token, loading, login, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
