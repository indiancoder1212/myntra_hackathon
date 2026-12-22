import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, clearTokens, getTokens, saveTokens } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    if (!getTokens().accessToken && !getTokens().refreshToken) {
      setLoading(false);
      return () => { active = false; };
    }
    api.get("/auth/me").then(value => {
      if (active) setUser(value);
    }).catch(() => {
      clearTokens();
      if (active) setUser(null);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  const login = async credentials => {
    const result = await api.post("/auth/login", credentials, { auth: false });
    saveTokens(result.tokens);
    setUser(result.user);
    return result.user;
  };

  const register = async details => {
    const result = await api.post("/auth/register", details, { auth: false });
    saveTokens(result.tokens);
    setUser(result.user);
    return result.user;
  };

  const logout = async () => {
    const refreshToken = getTokens().refreshToken;
    try {
      if (refreshToken) {
        await api.get("/auth/me");
        const currentRefreshToken = getTokens().refreshToken;
        if (currentRefreshToken) await api.post("/auth/logout", { refresh_token: currentRefreshToken });
      }
    } finally {
      clearTokens();
      setUser(null);
    }
  };

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
