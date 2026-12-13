const prefix = "/api/v1";
const storageKey = "teamfinder.tokens";
let refreshing;

function tokens() {
  return JSON.parse(sessionStorage.getItem(storageKey) || "null");
}

export function isSignedIn() {
  return Boolean(tokens()?.access);
}

export function signOut() {
  sessionStorage.removeItem(storageKey);
}

export async function signInWithPassword(data) {
  const pair = await request("/token/", { method: "POST", data });
  sessionStorage.setItem(storageKey, JSON.stringify(pair));
}

async function request(path, { method = "GET", data } = {}, access) {
  const headers = { Accept: "application/json" };
  let body = data;
  if (data && !(data instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(data);
  }
  if (access) headers.Authorization = "Bearer " + access;
  const response = await fetch(prefix + path, { method, headers, body, credentials: "omit" });
  if (response.status === 204) return null;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const message = result ? Object.entries(result).map(([field, messages]) =>
      field === "detail" ? messages : field + ": " + [].concat(messages).join(" ")).join(" ") : "Ошибка запроса";
    throw Object.assign(new Error(message), { status: response.status });
  }
  return result;
}

function refreshAccess(saved) {
  if (!refreshing) {
    refreshing = request("/token/refresh/", { method: "POST", data: { refresh: saved.refresh } })
      .then(({ access }) => {
        if (tokens()?.refresh === saved.refresh) {
          sessionStorage.setItem(storageKey, JSON.stringify({ ...saved, access }));
        }
      })
      .catch(error => {
        if ([400, 401].includes(error.status) && tokens()?.refresh === saved.refresh) signOut();
        throw error;
      })
      .finally(() => { refreshing = undefined; });
  }
  return refreshing;
}

export async function api(path, options) {
  const saved = tokens();
  try {
    return await request(path, options, saved?.access);
  } catch (error) {
    if (error.status !== 401 || !saved?.refresh) throw error;
    const current = tokens();
    if (current?.refresh !== saved.refresh) throw error;
    if (current.access === saved.access) await refreshAccess(saved);
    return request(path, options, tokens()?.access);
  }
}
