import type { components } from "./api-types";
import { clearToken, getToken, setToken } from "./auth";

export type Schemas = components["schemas"];
export type RunEventOut = Schemas["RunEventOut"];
export type CampaignOut = Schemas["CampaignOut"];
export type CampaignIn = Schemas["CampaignIn"];
export type ProspectDetail = Schemas["ProspectDetail"];
export type DraftOut = Schemas["DraftOut"];
export type ApprovalItem = Schemas["ApprovalItem"];
export type ActivityOut = Schemas["ActivityOut"];
export type RunOut = Schemas["RunOut"];

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function errorFrom(res: Response): Promise<ApiError> {
  let message = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") message = body.detail;
    else if (Array.isArray(body.detail) && body.detail[0]?.msg) message = body.detail[0].msg;
  } catch {
    /* keep default message */
  }
  return new ApiError(res.status, message);
}

function handleUnauthorized(status: number) {
  if (status === 401 && typeof window !== "undefined") {
    clearToken();
    if (!window.location.pathname.startsWith("/login")) window.location.assign("/login");
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("content-type")) headers.set("content-type", "application/json");
  if (token) headers.set("authorization", `Bearer ${token}`);
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Cannot reach the server. It may be waking up — try again in a few seconds.");
  }
  if (!res.ok) {
    handleUnauthorized(res.status);
    throw await errorFrom(res);
  }
  return (await res.json()) as T;
}

export async function login(password: string): Promise<void> {
  const out = await apiFetch<{ token: string }>("/api/login", {
    method: "POST",
    body: JSON.stringify({ password }),
  });
  setToken(out.token);
}

export function logout() {
  clearToken();
  if (typeof window !== "undefined") window.location.assign("/login");
}
