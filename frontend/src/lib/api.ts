import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const DEMO_MODE = process.env.VULNSCOPE_DEMO_MODE === "true";
const apiUrl = new URL(process.env.VULNSCOPE_API_URL || "http://127.0.0.1:8000");
if (apiUrl.username || apiUrl.password || apiUrl.pathname !== "/" ||
    apiUrl.search || apiUrl.hash || !["http:", "https:"].includes(apiUrl.protocol)) {
  throw new Error("VULNSCOPE_API_URL must be an HTTP(S) origin");
}
export const API_BASE = apiUrl.origin;
export const SESSION_COOKIE = "vs_session";

export async function serviceFetch(
  input: string | URL | Request,
  init?: RequestInit
) {
  const url = new URL(input instanceof Request ? input.url : input.toString());

  if (url.origin !== API_BASE) {
    throw new Error("Unexpected API destination");
  }

  const headers = new Headers(init?.headers);

  if (DEMO_MODE) {
    const key = process.env.VULNSCOPE_PROXY_KEY;
    if (!key || key.length < 32 || apiUrl.protocol !== "https:") {
      throw new Error("Public demo API configuration is incomplete");
    }
    headers.set("X-VulnScope-Proxy-Key", key);
  }

  return fetch(input, {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
  });
}

export async function authenticatedFetch(input: string | URL | Request, init?: RequestInit) {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const headers = new Headers(init?.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return serviceFetch(input, { ...init, headers });
}

export async function requireUser() {
  if (!(await cookies()).get(SESSION_COOKIE)?.value) {
    redirect("/login");
  }

  const response = await authenticatedFetch(`${API_BASE}/auth/me`);

  if (response.status === 401) {
    redirect("/login");
  }

  if (!response.ok) {
    throw new Error("Unable to verify session");
  }

  return response.json();
}
