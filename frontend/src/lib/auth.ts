// Login state and authenticated requests. Owner: Syed. Any module may use this.
//
//   const res = await apiFetch("/api/speaking/generate", { method: "POST", body: JSON.stringify({}) });
//
// It adds the login token, renews it once when it has expired, and sends the student to /login
// if that fails. Leave NEXT_PUBLIC_API_URL empty to proxy /api to Flask with next.config rewrites.
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "";
const KEY = "fenzo.auth";

export interface User {
  id: string;
  email: string;
  name: string;
  role: string;
  timezone: string;
}

interface AuthState {
  access_token: string;
  refresh_token: string;
  user: User;
}

function load(): AuthState | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(KEY);
  return raw ? (JSON.parse(raw) as AuthState) : null;
}

function save(state: AuthState): void {
  window.localStorage.setItem(KEY, JSON.stringify(state));
}

/** The logged-in student, or null. Only available in the browser. */
export function currentUser(): User | null {
  return load()?.user ?? null;
}

export function logout(): void {
  window.localStorage.removeItem(KEY);
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

/** The JSON body, or an ApiError with the server's message. */
export async function readJson<T>(res: Response): Promise<T> {
  const body = (await res.json().catch(() => ({}))) as T & { error?: string };
  if (!res.ok) throw new ApiError(body.error ?? `Request failed (${res.status})`, res.status);
  return body;
}

async function authenticate(path: string, body: Record<string, string>): Promise<User> {
  const res = await fetch(`${BASE}/api/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const state = await readJson<AuthState>(res);
  save(state);
  return state.user;
}

export function login(email: string, password: string): Promise<User> {
  return authenticate("login", { email, password });
}

export function register(name: string, email: string, password: string): Promise<User> {
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  return authenticate("register", { name, email, password, timezone });
}

async function renew(): Promise<boolean> {
  const state = load();
  if (!state) return false;
  const res = await fetch(`${BASE}/api/auth/refresh`, {
    method: "POST",
    headers: { Authorization: `Bearer ${state.refresh_token}` },
  });
  if (!res.ok) return false;
  const { access_token } = (await res.json()) as { access_token: string };
  save({ ...state, access_token });
  return true;
}

// Requests still waiting for the server, so the page can show a progress bar.
let pending = 0;
let busySinceMs = 0;
const listeners = new Set<() => void>();

function setPending(change: number): void {
  pending += change;
  if (pending > 0 && busySinceMs === 0) busySinceMs = Date.now();
  if (pending === 0) busySinceMs = 0;
  listeners.forEach((listener) => listener());
}

/** When the server started working on what is still pending, so the bar does not restart. */
export function busySince(): number {
  return busySinceMs;
}

export function pendingRequests(): number {
  return pending;
}

export function onPendingChange(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  setPending(1);
  try {
    return await sendWithLogin(path, init);
  } finally {
    setPending(-1);
  }
}

async function sendWithLogin(path: string, init: RequestInit): Promise<Response> {
  const send = () => {
    const headers = new Headers(init.headers);
    const token = load()?.access_token;
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (typeof init.body === "string") headers.set("Content-Type", "application/json");
    return fetch(`${BASE}${path}`, { ...init, headers });
  };
  let res = await send();
  if (res.status === 401 && (await renew())) res = await send();
  if (res.status === 401) {
    logout();
    const next = window.location.pathname + window.location.search;
    window.location.assign(`/login?next=${encodeURIComponent(next)}`);
  }
  return res;
}
