"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { API_BASE, SESSION_COOKIE, DEMO_MODE, authenticatedFetch, serviceFetch } from "@/lib/api";

async function post(path: string, data: object) {
  try {
    return await serviceFetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      cache: "no-store",
    });
  } catch {
    return null;
  }
}

async function createSession(email: string, password: string) {
  const response = await post("/auth/login", { email, password });

  if (!response?.ok) {
    redirect("/login?error=login");
  }

  await setSession(response);
}

async function setSession(response: Response) {
  const data = await response.json();

  (await cookies()).set(SESSION_COOKIE, data.access_token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: data.expires_in,
  });

  redirect("/");
}

export async function startDemo() {
  if (!DEMO_MODE) redirect("/login");
  const response = await post("/auth/demo", {});
  if (!response?.ok || !response.headers.get("content-type")?.includes("application/json")) {
    redirect("/login?error=demo");
  }
  await setSession(response);
}

export async function loginUser(formData: FormData) {
  if (DEMO_MODE) redirect("/login");
  await createSession(
    String(formData.get("email") ?? ""),
    String(formData.get("password") ?? "")
  );
}

export async function registerUser(formData: FormData) {
  if (DEMO_MODE) redirect("/login");
  const name = String(formData.get("name") ?? "");
  const email = String(formData.get("email") ?? "");
  const password = String(formData.get("password") ?? "");

  const response = await post("/auth/register", { name, email, password });

  if (!response?.ok) {
    redirect("/login?error=register");
  }

  await createSession(email, password);
}

export async function logoutUser() {
  try {
    await authenticatedFetch(`${API_BASE}/auth/logout`, {
      method: "POST",
    });
  } catch {
    // Clear the local cookie even when the backend is unavailable.
  }

  (await cookies()).delete(SESSION_COOKIE);
  redirect("/login");
}
