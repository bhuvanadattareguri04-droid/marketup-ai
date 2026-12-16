/**
 * MarketUp AI REST API client and JWT auth session management.
 */

const TOKEN_KEY = "marketup_token";
const USER_CACHE_KEY = "marketup_user_cache";

export const apiConfig = {
  baseUrl:
    window.location.protocol === "file:"
      ? "http://127.0.0.1:8000"
      : window.location.port && window.location.port !== "8000" && window.location.hostname === "127.0.0.1"
        ? "http://127.0.0.1:8000"
        : "",
};

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setSession(authResponse) {
  if (authResponse?.access_token) {
    localStorage.setItem(TOKEN_KEY, authResponse.access_token);
  }
  localStorage.setItem(
    USER_CACHE_KEY,
    JSON.stringify({
      user: authResponse.user || null,
      has_business_profile: Boolean(authResponse.has_business_profile),
    })
  );
}

export function getCachedSession() {
  try {
    const raw = localStorage.getItem(USER_CACHE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_CACHE_KEY);
}

export async function apiFetch(path, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response;
  try {
    response = await fetch(`${apiConfig.baseUrl}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error("Unable to reach the MarketUp AI server. Make sure the backend is running.");
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json();
  }

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/api/auth/login") && !path.startsWith("/api/auth/register")) {
      clearSession();
      if (!window.location.pathname.endsWith("login.html") && !window.location.pathname.endsWith("register.html")) {
        window.location.href = "login.html?reason=session_expired";
      }
    }
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg || String(d)).join(" ")
      : detail || `Request failed with status ${response.status}.`;
    const err = new Error(message);
    err.status = response.status;
    err.payload = payload;
    throw err;
  }

  return payload;
}

export async function requireAuth({ redirectIfMissing = true } = {}) {
  const token = getToken();
  if (!token) {
    if (redirectIfMissing) {
      window.location.href = "login.html";
    }
    return null;
  }
  try {
    const me = await apiFetch("/api/auth/me");
    localStorage.setItem(
      USER_CACHE_KEY,
      JSON.stringify({
        user: me.user,
        has_business_profile: Boolean(me.has_business_profile),
      })
    );
    return me;
  } catch (err) {
    if (redirectIfMissing && err.status === 401) {
      clearSession();
      window.location.href = "login.html";
    }
    throw err;
  }
}

export function logout() {
  clearSession();
  window.location.href = "login.html";
}

const mediaBlobCache = new Map();

/**
 * Fetch a protected /api/media/{media_id} image with the Bearer JWT and return a local Object URL.
 */
export async function loadAuthenticatedMediaUrl(imageUrl) {
  if (!imageUrl) return null;
  if (imageUrl.startsWith("blob:") || imageUrl.startsWith("data:")) {
    return imageUrl;
  }
  if (mediaBlobCache.has(imageUrl)) {
    return mediaBlobCache.get(imageUrl);
  }
  const token = getToken();
  if (!token) return null;

  const response = await fetch(`${apiConfig.baseUrl}${imageUrl}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error("Unable to load protected product image.");
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  mediaBlobCache.set(imageUrl, objectUrl);
  return objectUrl;
}
