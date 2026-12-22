const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
const ACCESS_KEY = "audegency-access-token";
const REFRESH_KEY = "audegency-refresh-token";

export function getTokens() {
  return {
    accessToken: sessionStorage.getItem(ACCESS_KEY),
    refreshToken: sessionStorage.getItem(REFRESH_KEY)
  };
}

export function saveTokens(tokens) {
  if (tokens?.access_token) sessionStorage.setItem(ACCESS_KEY, tokens.access_token);
  if (tokens?.refresh_token) sessionStorage.setItem(REFRESH_KEY, tokens.refresh_token);
}

export function clearTokens() {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

async function rawRequest(path, options = {}, accessToken = null) {
  const headers = new Headers(options.headers || {});
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", "Bearer " + accessToken);
  const response = await fetch(API_BASE + path, { ...options, headers });
  if (response.status === 204) return null;
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof payload === "object" ? payload?.detail || payload?.message : payload;
    const error = new Error(message || "Request failed (" + response.status + ")");
    error.status = response.status;
    throw error;
  }
  return payload;
}

let refreshPromise = null;
export async function apiRequest(path, options = {}) {
  const { accessToken, refreshToken } = getTokens();
  try {
    return await rawRequest(path, options, options.auth === false ? null : accessToken);
  } catch (error) {
    if (error.status !== 401 || options.auth === false || path === "/auth/refresh" || !refreshToken) throw error;
    if (!refreshPromise) {
      refreshPromise = rawRequest("/auth/refresh", {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken })
      }).then(tokens => {
        saveTokens(tokens);
        return tokens.access_token;
      }).catch(refreshError => {
        clearTokens();
        throw refreshError;
      }).finally(() => { refreshPromise = null; });
    }
    const nextAccess = await refreshPromise;
    return rawRequest(path, options, nextAccess);
  }
}

export const api = {
  get: (path, options = {}) => apiRequest(path, options),
  post: (path, body, options = {}) => apiRequest(path, { ...options, method: "POST", body: JSON.stringify(body ?? {}) }),
  patch: (path, body, options = {}) => apiRequest(path, { ...options, method: "PATCH", body: JSON.stringify(body ?? {}) }),
  delete: (path, options = {}) => apiRequest(path, { ...options, method: "DELETE" })
};
