import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const API_BASE = "http://127.0.0.1:8000";
export const SESSION_COOKIE = "vs_session";

export async function authenticatedFetch(
  input: string | URL | Request,
  init?: RequestInit
) {
  const url = new URL(input instanceof Request ? input.url : input.toString());

  if (![API_BASE, "http://localhost:8000"].includes(url.origin)) {
    throw new Error("Unexpected API destination");
  }

  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const headers = new Headers(init?.headers);

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  return fetch(input, {
    ...init,
    headers,
    cache: "no-store",
  });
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
